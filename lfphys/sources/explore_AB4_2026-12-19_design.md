# AB4, school optics, induction and mechanics: S34, S37, S38, S31, S04, S08, S11, S12 — design (2026-12-19)

This document designs batch **AB4** of the audiences plan (`lfphys/sources/audiences_2026-11-12_plan.md` §6.3, «Later
batches»: «SF5 optics (S34, S36, S37, S38), M5 induction with S31 and S32, SF6 (S04, S08, S11, S12)», «completes school
optics, electromagnetism and mechanics»), the plan's next batch after RB1, on the owner's words of 2026-12-19
(`AGENTS.md` §1, the last entry): «продолжай делать все по плану без остановок, у тебя есть 3 дня, если будут
проблемы, то принимай решения сам». Built already and not redone: S36 (`s36_lenses`, EX3), S32's AC part
(`s32_ac_filter`, EX3), S46 (`s46_oscillating_circuit`, EX4: the oscillating circuit, resonance and the transformer),
S03 (`s03_projectile`), S24–S27 (EX3, EX4). So AB4's open items are **S34** (reflection; plane and spherical
mirrors), **S37** (dispersion, the spectrum, colour; the rainbow), **S38** (interference and diffraction of light; the
grating; polarisation), **S31** (electromagnetic induction; Lenz's rule; the generator), **S04** (motion in a circle),
**S08** (the lever, pulleys, the inclined plane; the moment of a force), **S11** (universal gravitation, satellites,
the first cosmic velocity) and **S12** (the pendulum and the mass on a spring; damping, forced oscillations,
resonance); §1.2 decides what remains of «M5 induction» and of S32. This is the design only: it changes no code, no
test, no world and no shared file.

The owner's standard (`AGENTS.md` §1, 2026-11-18): «мы делаем достоверные и точные симуляции. это суть движка и всего
проекта. это не анимация и не упрощения, все должно строго считаться и соответствовать известным законам физики»; real
devices and materials «до реальных физических явлений»; Lab work a narrow bench used in right and wrong ways, nothing
hidden, no grading, the teacher changes the task (the owner: «это не проверочная работе, учащиеся не отвечают на
вопросы и от них ничего не нужно скрывать»); the PhET reference of 2026-11-14 («не нужно точное повторение»); school
simpler (rule 16); reviews only of what is new (2026-11-28); novelty first; unreproduced claims are hypotheses.

**How the numbers were obtained.** Every number marked *computed* was computed for this design by the scripts in
`explore_AB4_2026-12-19/` (each with its SPDX lines and `--help`; outputs beside them as `*.txt`), in Docker (image
`lfphys-viz`, `LFPHYS_NO_GPU=1`, `--memory 6g --cpus 4 --cpuset-cpus 0-3`, containers `lf-ab4-d-*`, the repository
mounted read-only): `ab4_mechanics.py` (S12, S04, S08, S11), `ab4_optics.py` (S34, S37, S38), `ab4_induction.py`
(S31: a prototype of M5's magnet, linkage and eddy-current parts), `ab4_budgets.py` (the atlases' sizes and CPU from
measured analogues), `quotes_check.py` (every «…» of this document searched in the downloaded texts). Numbers marked
*estimate* say how they were obtained; the world steps replace them by their computed values. A quotation «…» is a
quotation of a downloaded text or of the owner; this design's own names are in “…”. The downloads are kept outside
the repository (Appendix B); no e-mail address or personal identifier was sent in any request. Status tags:
[useful], [neutral], [weakens], [error in earlier].

---

## 0. Decisions in brief

1. **Eight school worlds, one per plan id** (§1.1): `s12_oscillations`, `s04_circular_motion`, `s11_satellites`,
   `s34_mirrors`, `s37_dispersion`, `s38_wave_optics`, `s31_induction`, `s08_simple_machines`. Each is a narrow bench of
   one topic, as EX4 decided for S24/S25/S27 (one law per world, its own curriculum anchors and «new» badge; the
   registry drops a planned item only by its folder); shared physics goes into the engine.
2. **S32 is closed** by `s32_ac_filter` (AC) and `s46_oscillating_circuit` (the rest); nothing of it is built in AB4.
   **What remains of M5** is the motion half of `core.em.induction`: permanent magnets as field sources, flux linkage
   of moving and rotating coils, the motional EMF as a source in `theories.approx.circuits` with the reaction force
   fed back to the mechanics, and eddy currents in thin axisymmetric conductors (pipe, ring) at a low magnetic Reynolds
   number (§1.2). Inductances, coupled windings and the transformer exist (`core.em.magnetostatics`, EX4).
3. **Three sub-batches of at most three worlds** (§8): **AB4-a mechanics S12, S04, S11 first**, then **AB4-b optics
   S34, S37, S38**, then **AB4-c S31 and S08**. AB4-a first because it gives the most for the least new engine: one
   new module (`core.mechanics.oscillators`: a bob on a thread or rod in air, a spring with its own mass and initial
   tension, a driven support, a damping disc) on top of what exists (`core.mechanics`' DOP853 with events and the
   forces' work, Morrison's sphere drag `drag_quadratic.cd_standard`, the WGS 84 gravity `earth_frame.normal_gravity`,
   `core.elliptic`, `theories.approx.newton`, `core.gravity.nbody`); its atlases cost minutes of CPU (§5: 0.29, 0.04
   and 0.01 h, *estimate*); and it opens seven FRP 9 labs on oscillations, the AQA required practical 7 and AP 1 units
   2 and 7.
4. **Real kit with printed data** where a maker prints it (§2–§4): LD Didactic's helical springs 352 07 / 08 / 10 / 11 /
   12 (k, max. load, length, diameter), the long pendulum's ball 346 39, the torsion pendulum 346 00, the double-slit and
   multiple-slit diaphragms 469 85 / 86 and the ruled grating 469 98, the coils 562 13 / 14 / 15 (already in the
   engine); the engine's real materials (fourteen SCHOTT glasses and fused silica, water by IAPWS R9-97, aluminium,
   silver and gold); NASA's Earth and Moon fact sheets. What no maker prints is an assumption shown with its band
   (a spring's own mass and initial tension, a thread's diameter, a magnet's remanence, a pipe's conductivity).
5. **What these benches compute that school simulations draw** (§1.3), each *computed* here: a pendulum's real
   damping by air (the bob by Morrison's curve; the thread, *estimate*, about as much again), its period's growth with
   amplitude by K(m) (+0.19 % at 10°, +18.0 % at 90°), the bob's size, buoyancy and added mass (+32 and +115 ppm for
   steel, +1292 ppm for wood); a spring's own mass (the m_s/3 rule good to 6.6·10⁻³ even at m_s = m) and initial
   tension (a single-load k 68.8 % high at 50 g); a resonance whose sharpness depends on the drive (Q_eff 85 → 38 for
   a drive of 2 → 10 mm with a disc damper); a conical pendulum that spirals in (−2.39 % in radius over 20 turns);
   real satellites and the Moon's period (+0.477 % without the Moon's own mass); a concave mirror's spherical
   aberration (0.816 mm at the rim of R = 200 mm, 35 µm best RMS spot) and off-axis astigmatism (3.06 mm at 10°),
   real coatings (gold 40.8 % at 450 nm, 95.9 % at 650 nm) and the back-silvered mirror's double image (front 5.28 %,
   main 87.6 %, 2.98 mm apart for 4 mm glass at 45°); prisms of real glasses (the spectrum 1.22° in fused silica, 10.25°
   in N-SF11, the violet trapped in N-SF66); the rainbow at 40.57–42.44° and a flask's bow shifted by its glass wall
   (42.95° against the drop's 41.83° at 550 nm, *computed* with an assumed n = 1.473); a soap film's colours from
   IAPWS water and Planck light; a grating's small-angle error (+8.09 % in λ at 600 lines/mm); real polarisers (k₁,
   k₂ *estimate*: crossed 0.091 %, a third at 45° 5.08 % instead of 12.5 %); a magnet's EMF in LD's coils (±410 mV
   at 0.3 m/s in 562 15) that a multimeter's display shows at 81 %; the same braking force in every LD coil when
   shorted (55–59 mN); a magnet falling in a copper pipe 1.4–3.6 times faster than the dipole formula says (the dipole
   overestimates the braking of a magnet as long as the bore is wide).
6. **The engine gains**, by sub-batch (§2.1, §3.1, §4.1): AB4-a `core.mechanics.oscillators` and a cylinder-drag
   model (the thread); AB4-b surfaces in any pose and non-sequential tracing in `core.optics.rays`, real metal mirrors
   (complex indices with the phases the tracer already carries), `core.optics.imaging` with mirrors,
   `core.optics.gratings` (rigorous coupled-wave analysis, checked by the FDTD with Bloch boundaries), new data
   (soda-lime and borosilicate glass, SCHOTT colour filter glasses, a polariser sheet, a colour chart, lamp lines);
   AB4-c `core.em.induction` (§1.2) and `core.mechanics.rigid` (bodies on axes with Coulomb friction, ropes, pulleys,
   blocks with stick–slip, the spring dynamometer as an instrument).
7. **Lab work** (§2–§4): every FRP lab of the eight topics has a bench with right and wrong ways, each outcome
   computed here or named for the world step to compute and assert on the built atlas.
8. **Budgets** (§5, *estimate* from measured analogues): the eight worlds 17 MB together, each under 4.3 MB (target 12),
   every atlas under 2.9 MB (target 6); CPU 7.3 h in all, S34 the largest (4.8 h: S36's strip with a mirror), in CI
   72–143 min of the record job's 340.
9. **Questions** (§9): eight, each with the integrator's recommendation first; none blocks AB4-a.

---

## 1. What is common

### 1.1 The worlds, their ids and audiences

| world | title (“…”: ours) | plan item | anchors (`planned.json`; proposed additions checked in §1.4) |
|---|---|---|---|
| `s12_oscillations` | “The pendulum and the spring: damping, forced oscillations, resonance” | S12 | FRP 9, FRP 11, AP1 unit 7, IB C.1; proposed AQA-7408 3.6.1.3, 3.6.1.4 |
| `s04_circular_motion` | “Motion in a circle: the conical pendulum” | S04 | FRP 9, FRP 10, AP1 unit 2, IB A.2; proposed AQA-7408 3.6.1.1 |
| `s11_satellites` | “Gravitation and satellites: Newton's cannon and the first cosmic velocity” | S11 | FRP 9, FRP 10, IB D.1, AP1 unit 2; proposed AQA-7408 3.7.2.4 |
| `s34_mirrors` | “Mirrors: the law of reflection, plane and curved mirrors” | S34 | FRP 9, FRP 11, AP2 unit 13 |
| `s37_dispersion` | “Dispersion: the prism, the spectrum, colour and the rainbow” | S37 | FRP 9, FRP 11; proposed AP2 unit 13 (refraction; AP names no dispersion, §1.4) |
| `s38_wave_optics` | “Interference, diffraction and polarisation of light” | S38 | FRP 9, FRP 11, IB C.3, AP2 unit 14; proposed AQA-7408 3.3.1.2, 3.3.2.1, 3.3.2.2 |
| `s31_induction` | “Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator” | S31 | FRP 8, FRP 11, AP2 unit 12, IB D.4; proposed AQA-7408 3.7.5.4 |
| `s08_simple_machines` | “Simple machines: the lever, pulleys and the inclined plane” | S08 | FRP 7, FRP 9, FRP 10, AP1 units 5, 6, IB A.4; proposed AQA-7408 3.4.1.2 |

All school (`ui: school`), no law parameters (rule 4). The ids are free (no `s04_`, `s08_`, `s11_`, `s12_`, `s31_`,
`s34_`, `s37_`, `s38_` folder; the toys `s96`–`s98` sit in `tests/site_worlds/`). **One world or several** was weighed
as in EX4 §1.1 (way B chosen there): one world per plan id; S04 is not folded into S12 (a conical pendulum is a
pendulum, but S04 is grade 9–10 kinematics and dynamics with its own FRP demonstration and AQA section), S11 not into
`u34_orbits` (a university world; rule 14), S34/S37 not into `s36_lenses` (public, its atlases measured, re-keying it
re-records 4.4 h of CPU, about 1.1 h of CI wall: the workflow's note; §9 Q7).

`related` (§9 Q7): within AB4 the new worlds of a topic link each other (S12 ↔ S04; S34 ↔ S37 ↔ S38; S31 ↔ S12 through
the eddy brake later); links to the existing worlds (`s36_lenses`, `u35_optics_bench`, `u34_orbits`, `u32_double_slit`,
`u44_mie_scattering`, `s46_oscillating_circuit`, `s03_projectile`) are mutual by `test_related_links_point_somewhere_and_are_mutual`,
so each costs an edit of the existing world's `VIZ` and its re-recording.

### 1.2 What remains of S32 and of M5

**S32** («The oscillating circuit, alternating current, resonance, the transformer» in `planned.json`) is covered:
its AC part by `s32_ac_filter` (EX3), the oscillating circuit, resonance and the transformer by `s46_oscillating_circuit`
(EX4; `STATUS.md` V55 (x) closed 2026-12-10). Its `planned.json` entry is dropped by the site's build because the folder
`s32_ac_filter` exists; nothing of S32 is in AB4 [neutral].

**M5** of the plan (§6.1: «quasi-static induction: flux through moving, rotating, deforming loops, EMF and induced
currents coupled with M2 and the mechanics of M1 (Lenz forces, eddy-free first scope), self and mutual inductance,
transformer») is half built: self and mutual inductance of real windings with iron (`core.em.magnetostatics`), coupled
windings and the transformer with a hysteretic core (`theories.approx.circuits`, `theories.models.iron_core`) exist.
**What remains**, built in AB4-c as `core.em.induction` (§4.1): (a) permanent magnets as sources (a uniformly
magnetised body as its equivalent surface current: axisymmetric bodies in closed form by K(m), E(m), any shape by
`magnetostatics`' source field); (b) the flux linkage of a coil against a body's position and angle, tabulated with
its error; (c) the motional EMF −dΨ/dt as a source of `theories.approx.circuits` and the force i·∂Ψ/∂x (torque
i·∂Ψ/∂θ) fed back to the body's equation of motion, solved together; (d) eddy currents in thin axisymmetric conductors
(a pipe, a ring) where the magnetic Reynolds number μ₀σvw ≪ 1 (checked per point; *computed* 3·10⁻³–7·10⁻³ for the
pipe of §4.2); (e) the ledger mechanical → electrical → heat. It also serves S29 and S30 of AB3 and the laboratories
p06 and p09 later.

### 1.3 Prior art: what existing simulations compute, and what these benches add

Read for this design (Appendix B): PhET's model notes of *Pendulum Lab*, *Masses and Springs*, *Gravity and Orbits*,
*My Solar System*, *Kepler's Laws*, *Balancing Act*, *Faraday's Law*, *Faraday's Electromagnetic Lab*, *Geometric
Optics*, *Bending Light* and *Wave Interference*.

| topic | PhET (its own model notes) | what our bench computes in its place |
|---|---|---|
| pendulum (S12, S04) | *Pendulum Lab*: «Drag (c * v^2 * m^(2/3))» with a «drag coefficient» c of the sim's own; «Gravity of Earth = 9.81 m/s^2» | the bob's drag from Morrison's measured sphere curve at the instantaneous Re (921 at 10° on 1 m), the thread's own drag (*estimate*, a cylinder correlation), buoyancy and added mass, the bob's moment of inertia, g from the WGS 84 normal gravity at the school's latitude (9.81571 m/s² at 55.75° N, 9.79748 at 35.17° N, *computed*) |
| spring (S12) | *Masses and Springs*: «The spring object can have underdamped and overdamped oscillations depending on the coefficient value of the damping slider.»; AP 1 itself: «An ideal spring has negligible mass» | LD's springs with their printed k; the spring's own mass (exact x tan x = m_s/m) and a close-wound spring's initial tension, which makes the «known masses and a meterstick» k differ from the «known masses and a stopwatch» k (AP 1's own desktop task, §1.4); a disc damper's quadratic drag, so the resonance's sharpness depends on the drive |
| orbits (S11) | *Gravity and Orbits*: a symplectic integrator; *My Solar System*: «The bodies sizes are greatly exaggerated»; AP 1 suggests «My Solar System» for circular orbits | the Earth's GM, radius and rotation, real satellites and the Moon from NASA's fact sheet (the two-body correction computed), Newton's cannon by the exact conic against an integration, and the air's drag on the cannonball computed to say why the cannon is a thought experiment |
| lever (S08) | *Balancing Act*: «This is the reason that we chose to place the pivot point of the plank just above the plank rather than beneath it.» | a real lever's own weight and its pivot's friction (a balance band, not a point), the dynamometer's angle and its own weight, a pulley's mass and axle friction, a block's static and kinetic friction on an incline |
| induction (S31) | *Faraday's Electromagnetic Lab*: «Resistance of the coil is constant; it does not vary with the loop area and number of loops.»; «The pickup coil exerts a drag force on the turbine that is proportional to the strength of the magnet, number of loops and loop area of the pickup coil.» | LD's coils with their printed N, R and L; the magnet's flux linkage from its geometry and remanence; the EMF into the scope's and the multimeter's real inputs; the braking force from the coil's own current (equal for coils of equal copper, *computed*); a magnet's terminal speed in a real pipe |
| mirrors (S34) | *Geometric Optics*: «The mirror is modeled as a lens with index of refraction = 2.»; «The flat mirror is modeled as a convex mirror with a very large focal length (100,000 cm).»; «The position of the image is approximated by the _thin lens equation_» | exact reflection on spheres and conics (spherical aberration, off-axis astigmatism, the paraboloid's perfect focus), real coatings' reflectance and colour, the back-silvered mirror's ghost, the image on a screen with its brightness (S36's imaging with a mirror) |
| dispersion (S37) | *Bending Light*: Sellmeier dispersion in prisms; «There is no attenuation in the simulation, either at surfaces or in vacuum.»; white light drawn by rasterising rays | fifteen real glasses and IAPWS water, Fresnel losses and the glass's absorption on every ray, the spectrum's width and purity against the slit, the rainbow's angles per wavelength and a flask's glass wall, colours computed from spectra (CIE) |
| interference, diffraction (S38) | *Wave Interference*: «The point sources are always in-phase.»; «To simulate the wavelength-dependence of the FFT, we artificially rescale the size of the aperture itself based on the wavelength» | LD's real slits (b = 0.20 mm, g = 0.25–1.00 mm; the missing orders where g/b is whole), exact scalar diffraction, a grating's efficiencies by a rigorous method, the soap film's colours from water's index, polarisers with real principal transmittances |

**What they do not add**: no new law (every one is textbook); the models of a thread's drag, a disc's drag, a
pivot's friction and a polariser sheet are fitted or correlated data, stated as such; nothing for researchers. The
claims “about as much damping from the thread as from the bob” and “a flask's bow 1.1° from the drop's” are
*estimates* resting on stated assumptions (a cylinder correlation; a glass index) and hypotheses until the world
steps compute them with read data.

### 1.4 Curriculum anchors, verified (Appendix B: FRP 7–9 and 10–11 of 2025, AQA 7408 v1.3, the AP 1 and AP 2 CEDs)

- **S12**. FRP grade 9: «Математический и пружинный маятники.», «Затухающие колебания. Вынужденные колебания.
  Резонанс.»; demonstrations «Наблюдение колебаний груза на нити и на пружине.», «Наблюдение вынужденных колебаний и
  резонанса.»; labs «Определение частоты и периода колебаний математического маятника.», «Исследование зависимости
  периода колебаний подвешенного к нити груза от длины нити.», «Исследование зависимости периода колебаний пружинного
  маятника от массы груза.», «Проверка независимости периода колебаний груза, подвешенного к нити, от массы груза.»,
  «Измерение ускорения свободного падения.», «Определение жесткости пружины.». Grade 11: «Представление о затухающих
  колебаниях. Вынужденные механические колебания. Резонанс.»; demonstrations «Наблюдение затухающих колебаний.»,
  «Исследование свойств вынужденных колебаний.», «Наблюдение резонанса.»; lab «Исследование зависимости периода малых
  колебаний груза на нити от длины нити и массы груза.». AQA 3.6.1.3 «Effects of damping on oscillations.»,
  «Required practical 7: Investigation into simple harmonic motion using a mass–spring system and a simple
  pendulum.»; 3.6.1.4 «Resonance and the effects of damping on the sharpness of resonance.». AP 1: «The period of a
  simple pendulum displaced by a small angle is given by the equation», «An ideal spring has negligible mass and
  exerts a force that is proportional to the change in its length as measured from its relaxed length.», and its
  desktop tasks «Have students determine the spring constant of a spring using (1) known masses and a meterstick only
  and then (2) known masses and a stopwatch only.» and «Have students use a pendulum to determine the acceleration
  due to gravity.».
- **S04**. FRP grade 9: «Равномерное движение по окружности. Период и частота обращения. Линейная и угловая скорости.
  Центростремительное ускорение.»; demonstration «Наблюдение движения тела по окружности.». Grade 10: «Криволинейное
  движение. Движение материальной точки по окружности с постоянной по модулю скоростью.»; demonstration «Направление
  скорости при движении по окружности.». AQA 3.6.1.1: «an acceleration and requires a centripetal force», «Radian
  measure of angle.». [neutral] No FRP 2025 lab names circular motion; the conical-pendulum lab (§2.3) is the bench's
  own; AQA's skills column for 3.6.1.1 begins «Estimate the acceleration and».
- **S11**. FRP grade 9: «Сила тяжести и закон всемирного тяготения. Ускорение свободного падения. Движение планет вокруг
  Солнца. Первая космическая скорость. Невесомость и перегрузки.»; grade 10: «Закон всемирного тяготения. Сила
  тяжести. Первая космическая скорость.», «движение искусственных спутников». AQA 3.7.2.4: «Orbital period and speed
  related to radius of circular orbit;», «Escape velocity.», «Synchronous orbits.». AP 1 2.9.B: «Describe circular
  orbits using Kepler’s third law.», «For a satellite in circular orbit around a central body, the satellite’s
  centripetal acceleration is caused only by gravitational attraction.».
- **S08**. FRP grade 7: «Простые механизмы: рычаг, блок, наклонная плоскость. Правило равновесия рычага. Применение
  правила равновесия рычага к блоку. «Золотое правило» механики.»; labs «Исследование условий равновесия рычага.»,
  «Измерение КПД наклонной плоскости.». Grade 9: «Равновесие твердого тела с закрепленной осью вращения. Момент силы.
  Центр тяжести.»; lab «Определение работы силы упругости при подъеме груза с использованием неподвижного и подвижного
  блоков.». Grade 10: «Момент силы относительно оси вращения. Плечо силы. Условия равновесия твердого тела.»; lab
  «Исследование условий равновесия твердого тела, имеющего ось вращения.». AQA 3.4.1.2: «Moment defined as force ×
  perpendicular distance from the point to the line of action of the force.», «Principle of moments.».
- **S31**. FRP grade 8: «Опыты Фарадея. Явление электромагнитной индукции. Правило Ленца. Электрогенератор.»;
  demonstrations «Опыты Фарадея.», «Зависимость направления индукционного тока от условий его возникновения.»,
  «Электрогенератор постоянного тока.»; lab «Опыты по исследованию явления электромагнитной индукции: исследование
  изменений значения и направления индукционного тока.». Grade 11: «Явление электромагнитной индукции. Поток вектора
  магнитной индукции. Электродвижущая сила индукции. Закон электромагнитной индукции Фарадея.», «Правило Ленца.»;
  demonstration «Зависимость электродвижущей силы индукции от скорости изменения магнитного потока.»; lab «Исследование
  явления электромагнитной индукции.»; devices «генератор переменного тока». AQA 3.7.5.4: «Faraday’s and Lenz’s
  laws.»; 3.7.5.3: «Required practical 11: Investigate, using a search coil and oscilloscope, the effect on magnetic
  flux linkage of varying the angle between a search coil and magnetic field direction.». AP 2 12.4: «Lenz’s law is
  used to determine the direction of an induced emf resulting from a changing magnetic flux.».
- **S34**. FRP grade 9: «Отражение света. Плоское зеркало. Закон отражения света.»; demonstration «Получение
  изображений в плоском, вогнутом и выпуклом зеркалах.»; labs «Исследование зависимости угла отражения светового луча
  от угла падения.», «Изучение характеристик изображения предмета в плоском зеркале.». Grade 11: «Отражение света.
  Законы отражения света. Построение изображений в плоском зеркале.». AP 2 13.2: «The focal point of a spherical mirror
  may be approximated as a point located on the principal axis of the mirror halfway between the surface of the mirror
  and the center of the mirror’s radius of curvature.» and its boundary «AP Physics 2 limits the study of mirrors to
  plane mirrors, convex spherical mirrors, and concave spherical mirrors.» — the bench computes how good «may be
  approximated» is (§3.2).
- **S37**. FRP grade 9: «Разложение белого света в спектр. Опыты Ньютона. Сложение спектральных цветов. Дисперсия
  света.»; demonstrations «Разложение белого света в спектр.», «Получение белого света при сложении света разных
  цветов.»; labs «Опыты по разложению белого света в спектр.», «Опыты по восприятию цвета предметов при их наблюдении
  через цветовые фильтры.». Grade 11: «Дисперсия света. Сложный состав белого света. Цвет.»; demonstrations «Наблюдение
  дисперсии света.», «Получение спектра с помощью призмы.»; lab «Наблюдение дисперсии света.». [weakens] The registry
  wants an AP, IB or AQA anchor beside the FRP one: AP 2 13.3 treats refraction («The index of refraction of a given
  medium is inversely proportional to the speed of light in the medium.») without naming dispersion, and AQA's only
  «Material and modal dispersion.» is about fibres; proposed: `{AP2, unit 13}` with this caveat in the world's README.
- **S38**. FRP grade 9: demonstration «Волновые свойства света.». Grade 11: «Волновая оптика. Интерференция света.
  Когерентные источники.», «Дифракция света. Дифракционная решетка. Условие наблюдения главных максимумов при падении
  монохроматического света на дифракционную решетку.», «Поляризация света.»; demonstrations «Наблюдение интерференции
  света.», «Наблюдение дифракции света.», «Получение спектра с помощью дифракционной решетки.», «Наблюдение поляризации
  света.», «Определение длины волны лазера.». AQA 3.3.2.1: «Interference and diffraction using a laser as a source of
  monochromatic light.», «Required practical 2: Investigation of interference effects to include the Young’s slit
  experiment and interference by a diffraction grating.», «Students are expected to show awareness of safety issues
  associated with using lasers.»; 3.3.2.2 «Plane transmission diffraction grating at normal incidence.»; 3.3.1.2
  «Polarisation as evidence for the nature of transverse waves.», «Applications of polarisers to include Polaroid
  material and the alignment of aerials for transmission and reception.», «Malus’s law will not be expected.». AP 2
  14.9: «The spectrum of colors observed in oil films and soap bubbles arises from differences in the thickness of the
  film.».
- **IB 2025**: the guide is not public (EX4 §1.3); the IB anchors are kept from `planned.json` and not quoted.

### 1.5 Time on the screens; how a student builds the bench

As EX3 and EX4: fixed benches with slots, every placement a computed point, the wrong placements included; each screen
one clock: **time** (a swing, a fall, a turn of the generator), an **axis** (F-L1: the drive's frequency for a
resonance curve; a screen's position for a mirror's strip; a film's thickness), or **static**. No framework change is
needed in AB4: time screens with events, axis screens, images in a point (F-L3) and the 2-D/3-D view switch (F-L2)
exist. New schematic kinds for S31 (a magnet, a ring on a pivoted bar, a pipe) are one small step (§4.1).

---

## 2. Sub-batch AB4-a: mechanics (S12, S04, S11)

### 2.1 The engine: `core.mechanics.oscillators` (new) and a cylinder's drag (new model)

Layers as `LAYERS.md`: the equations of motion in the core; drag laws and correlations in `theories.models`.

- **A bob on a thread or a rod** (`Pendulum`): a sphere (diameter, density) on a massless thread of length l to its
  centre, or on a rigid rod (its own mass and length); the plane pendulum θ(t) and the spherical pendulum (θ, φ) for
  the conical motion; the generalised forces of gravity g (a number or `earth_frame.normal_gravity` at a latitude),
  buoyancy and added mass (as `particle.Medium`: ρ_f·V·g and C_A·ρ_f·V with C_A = ½ for a sphere, Magnaudet et al. as
  EX1), the bob's drag ½ρC_d(Re)A|v|v with `drag_quadratic.cd_standard` (Morrison, every Re ≤ 10⁶; the engine's
  constant-C_d model is not valid below Re 10³, and a 1 m pendulum's bob at 10° has Re ≤ 921, *computed*), the
  thread's drag (below), and the moment of inertia of the sphere (I = m(l² + 2r²/5)). The tension is computed (a check
  that the thread stays taut: refused when it goes slack, a large-amplitude case). DOP853 with events (turning
  points, zero crossings, full turns), the work of every force carried (E_k + E_p − W = E₀, a running check as
  `particle.fly`).
- **A spring with its own mass** (`Spring`): a uniform helical spring (k, its mass m_s, its free length; for a
  close-wound spring an initial tension F₀ below which it does not extend), an end mass m; the motion by the
  continuum's modes (the fundamental from x tan x = m_s/m and the higher ones, so a jerked start shows them) or a
  chain of N masses as the second method; the max. load from the maker's sheet a refusal; a support driven by a
  motor's eccentric y = Y cos ωt.
- **Dampers**: a disc broadside in air or water (½ρC_dA|v|v with a published flat-disc C_d, to be read in step E-OSC;
  1.17 used here, *estimate*), the bob's own drag.
- **A thread's drag** (`theories.models.drag_cylinder`, new): a circular cylinder in cross-flow, C_d(Re) from a read
  source over 0.1 < Re < 10⁵, each thread element at its own speed s·θ̇. Here White's C_d = 1 + 10 Re^(−2/3)
  (*estimate*, not read for this design) with a 0.3 mm thread: on the steel bob of §2.2 the thread's drag nearly
  doubles the damping (§2.2). Without the model the damping is understated (stated).
- **Satellites** (S11, small): `theories.approx.newton` (the exact conic and DOP853) and `core.gravity.nbody` exist;
  added: the launch from a rotating Earth (the ground speed + ΩR cos φ eastward), the landing point of a conic by
  the closed form, the real data (NASA's fact sheets; JPL's mean elements of Jupiter's Galilean moons, to be read).
- **Tests** (each against a closed form or a second method): the period against 2K(m)/π (*computed*: DOP853 against
  `core.elliptic.ellipk` within 4.3·10⁻¹⁴ from 5° to 170°); the conical pendulum's T = 2π√(h/g) and tension mg L/h
  (*computed* to the printed digits); the spring's x tan x against a chain of 200 and 400 masses with Richardson
  (*computed* within 6·10⁻¹²); buoyancy and added mass against the vacuum flight rescaled (as EX1); the drag's work
  against the energy lost; the driven spring's steady state by harmonic balance against the time integration
  (*computed* within 10⁻⁵ of the peak, §2.2); the cannon's landing by the conic against DOP853 (*computed* within
  5·10⁻¹⁰ degree, §2.4).

*Note after the implementation (step E-OSC, 2026-12-19).* `core.mechanics.oscillators` and
`theories.models.drag_cylinder` are built; every test of §2.1 is met (`lfphys/sources/oscillators_2026-12-19.md` §5):
the period against 2K(m)/π from 5° to 170° within 6.5·10⁻¹⁰ (a rod above 90°; a thread is refused as slack, as it
should be, above 90° from rest); the conical pendulum's closed forms to 10⁻¹² and 10⁻¹⁵; x tan x against the chains
with Richardson 2·10⁻¹²; buoyancy and added mass against the vacuum swing rescaled (+115.1 / +1291.5 ppm); the drag's
work against the energy lost; harmonic balance against DOP853 2.5·10⁻⁷ of the peak. Measured beside the design's: (P)
the bob alone 9.894 / 9.488 / 9.021° after 10 / 50 / 100 periods (= the design); with the thread by the read
correlation of Sucker & Brauer (not White's estimate) 9.803 / 9.076 / 8.285° (design 9.786 / 9.000 / 8.153), the wood
bob halved in 39 periods (design 36); (C) −2.394 % in 20 turns (= the design), −3.219 % with the thread; a disc C_D
1.17 read (White, Table 7.3); the thread's correlation read (Sucker & Brauer via Martin 2002), so question 4's
fallback was not needed. [error in earlier] §2.2's Explore «Resonance» and way 10 (a 10 cm disc in air, drives 2–10
mm: peaks 207–462 mm) exceed the 98 mm at which the hanging spring's coils close (F₀ = 0; 78 mm at F₀ = 0.20 N); the
engine refuses those runs (`oscillator.coils_closed`); the water disc (5 cm, 1 mm thick: its added mass 41.6 g moves
f₀ to 1.338 Hz) gives peaks 17.1 / 27.2 / 38.8 mm, Q_eff 7.0 / 4.4 / 3.1 at Y 2 / 5 / 10 mm; in air the drive must
stay ≤ 0.45 mm. §5's S12 CPU: a 60 s pendulum point with the thread's drag 1.0–5.0 s (the grid's corners), a
resonance frame from the harmonic-balance start 0.5–0.8 s.

*Review R-AB4a (processed 2026-12-20, PA2).* The engine's behaviour is unchanged (the review's engine checks T1–T4
give the same numbers); its `validity` states the still fluid and the energy balance as measured (2·10⁻⁸ over 100
periods); `Pendulum.static_pull` gives the pull of a dynamometer holding a pendulum at rest; eight tests close the gaps
the review's mutants found.

### 2.2 `s12_oscillations` “The pendulum and the spring: damping, forced oscillations, resonance”

**The bench.** A steel bob of 25.4 mm (a bearing ball; 67.35 g, *computed* from 7850 kg/m³), a wooden bob of the same
size (*estimate*: oak 700 kg/m³) and LD's ball 346 39 («Ball diameter: 60 mm Weight: 0.8 kg»; its 7.07 g/cm³ suggests
cast iron or a hollow ball, *computed*: the step asks no more of it than its printed mass and size) on a 0.3 mm thread
(*estimate*), a stand with a scale; LD's helical springs 352 10 («Spring constant: 3 Nm -1 max. load: approx. 2 N
Length: 15 cm Diameter: 3 cm»), 352 07 («Spring constant: 10 Nm - 1 max. load: 5 N Length: 12 cm Diameter: 2 cm»),
352 08 («Spring constant: 25 Nm - 1 max. load: 5 N Length: 12 cm Diameter: 1.5 cm»), 352 12 («Spring constant: 32 Nm -1
Max. load: 10 N Length: 35 cm Diameter: 3.5 cm»; LD prints neither a spring's mass nor its initial tension: both stated
assumptions with their sensitivity); slotted masses; a hand stopwatch (the reaction time a stated model, *estimate*
σ ≈ 0.1 s) and a light gate (1 ms); for forced oscillations a motor with an eccentric (1–3 Hz, amplitude 2–10 mm) and
a damping disc of 10 cm in air or 5 cm in water.

**Watch** (three recordings, captions EN/RU with the run's numbers): “The swing decays” (the steel and the wooden bob
from 30° side by side, the period first longer, then nearer 2π√(l/g) as the swing decays; the ledger: drag of the bob,
of the thread); “Amplitude matters” (5°, 45° and 90° released together: they separate, +0.0476 %, +3.997 %, +18.03 %
in period, *computed*); “Resonance” (the drive's frequency stepped through f₀, the amplitude building up).

**Explore.**

| screen | clock | controls (grid) | points | shows |
|---|---|---|---|---|
| “Pendulum” | time 0–60 s | length {0.25, 0.5, 1.0, 2.0 m} × amplitude {5°, 20°, 45°, 90°} × bob {steel 25.4 mm, wood 25.4 mm, LD 346 39} | 48 | the swing, θ(t), the last and the mean period with 2π√(l/g) and 2K(m)/π beside, the energy left and its losses per part |
| “Spring” | time 0–20 s | spring {352 10, 352 07, 352 08} × mass {50, 100, 200 g} × start {2, 5 cm} | 18 (points over the max. load refused with the sheet's value) | the motion, T and 2π√((m + m_s/3)/k) beside, the static stretch |
| “Resonance” | axis over the drive's frequency, 41 values around f₀ | drive {2, 5, 10 mm} × damper {none, disc in air, disc in water} (352 07 + 100 g) | 9 | each frame the steady state: the amplitude, the phase lag, the curve so far |

**Lab work** (nothing judged; the task sheet with grade-9 and grade-11 variants):

| part | grid | stop |
|---|---|---|
| 1 “Period and length” (FRP 9 and 11 labs) | l {0.2, 0.4, 0.6, 0.8, 1.0, 1.2 m} × bob {steel, wood} × amplitude {5°, 30°} × timing {one period by hand, 10 periods by hand, light gate} | 72; the ruler reads the thread to the knot at the bob's top (the student adds r or not) |
| 2 “g from a pendulum” (FRP 9; AP 1's desktop task) | on part 1's atlas: T²(l) with `line` → 4π²/g | — |
| 3 “The spring's k two ways” (FRP 9 «Определение жесткости пружины»; AP 1's task) | spring {352 10, 352 07, 352 08} × mass {6 values ≤ the max. load} × method {stretch by a ruler, period by the light gate} | 36 |
| 4 “The resonance curve” (FRP 11; AQA 3.6.1.4) | on Explore “Resonance” | — |

**The ways** (*computed*, `ab4_mechanics.txt` (P), (S), (F); steel bob, l = 1.000 m to its centre, g = 9.81571 m/s²
at 55.75° N, unless said):

| # | what the student does | what follows |
|---|---|---|
| 1 | takes l to the bob's top (the knot) | g −1.674 % |
| 2 | takes l to the bob's bottom | g +0.855 % |
| 3 | releases at 20°, 30°, 45° | g −1.516 %, −3.393 %, −7.540 % (the period +0.767 %, +1.741 %, +3.997 %) |
| 4 | counts the release as «one» | n = 10: g +20.50 %; n = 20: +9.80 %; n = 30: +6.34 % |
| 5 | times one period by hand | ±19.9 % in g for a 0.2 s reaction error; 20 periods ±1.0 % |
| 6 | uses 9.81 as «the» g | the school's g is 9.81571 (Moscow) or 9.79748 (Nicosia) m/s²: the lab's 0.1 % differences are latitude |
| 7 | the wooden bob | its period +1292 ppm by buoyancy and added mass (steel +115 ppm), g −0.26 %; its swing halves in 76 periods (36 with the thread, *estimate*), the steel bob's falls from 10° to 9.02° in 100 (8.15° with the thread) |
| 8 | k from one load's stretch, a close-wound spring with F₀ = 0.20 N (*estimate*) | 50 g: k 68.8 % high; 100 g: 25.6 %; 500 g: 4.3 %; the slope of F(x) over two loads and the period give k |
| 9 | ignores the spring's own mass in k = 4π²m/T² | k high by m_s/(3m): +3.3 % at m_s/m = 0.1, +33 % at m_s = m; the m_s/3 rule itself is within 1.1·10⁻⁴ at m_s/m = 0.1 and 6.6·10⁻³ at m_s = m |
| 10 | reads the resonance's sharpness as a property of the oscillator | with the disc in air, drive 2 / 5 / 10 mm: peak/Y 103 / 65 / 46, Q_eff 85 / 54 / 38 (harmonic balance = DOP853 to 10⁻⁵ of the peak): a quadratic damper's Q depends on the amplitude |

*Note after the implementation (step W12, 2026-12-19/20).* `s12_oscillations` is built as §2.2 with these changes.
(1) The forced oscillations, by the integrator's decision on E-OSC's open item (`STATUS.md` V58 (a)) ([error in
earlier] in §2.2: a 10 cm disc in air at 2–10 mm would swing the end 207–474 mm, past the 98 mm at which the hanging
spring's coils close): both media on the same LD 352 07 + 100 g — the 10 cm disc in air at 0.05 / 0.1 / 0.2 mm and the
5 cm disc in water at 0.05–10 mm; the air's 0.5 / 2 / 5 / 10 mm are refused with the engine's message (a wrong way of
Lab part 4); no «none» damper (without damping there is no steady state); 14 points (10 built) of 41 frequencies each,
each point's own. (2) Way 9's sign ([error in earlier]): k = 4π²m/T² without m_s is low. (3) Way 4 counted as a
student does (the release as «one», nine periods for ten): +23 %, not +20.5 %. (4) Lab part 2 has its own atlas (the
steel ball or LD's ball × Moscow or Nicosia × six lengths, 0.25–2 m); part 3's method is not a grid dimension (the
ruler and the gate read the same point: 18 points, not 36), nor is part 1's timing (24 points, not 72). (5) The
«Computed for this bench» references: part 1 2π/√g, part 2 4π²/g in each place, part 3 each spring's k and 4π²/k of
352 07; part 4 none (its plot's x is the axis; the resonance's frequency and Q are the screen's readouts).
*Review R-S12 (processed 2026-12-20, PA3).* (6) The thread has its mass (polyamide 1140 kg/m³, 0.3 mm assumed; LD's
steel wire): with it the wooden bob's period equals the steel bob's within the gate's 1 ms (+0.015 % in the small swing;
+0.072 … −0.26 % over the thread's band, the sign the thread's), and the `decay` first periods are 2.0532 / 2.0511 s.
(7) The springs ([error in earlier] in §2.2's F₀ and W12's 10 g): LD's own measuring example P1.2.1.1 puts the line of
the stretch against the load through the origin, so the bench has no initial tension (bands 0–0.12 / 0–0.14 N), and the
coils' mass follows from k and their size by the engine's `helical_coil` (27.7, 20.6, 12.4 g; 352 10 an open coil, as
its photograph shows); way 8 (F/x from one load) is then the slope within the ruler's 1 mm, way 9 −16.1 % at 50 g. (8)
The disc's steady C_D stays the model; no disc in oscillating flow was found measured at the bench's frequency parameter;
Keulegan & Carpenter's plates give each point a band (the peaks and Q_eff roughly halved). (9) The water is unbounded (a
tank 60 cm across, the disc ≥ 20 cm deep and above the bottom), drawn cut off. (10) Measured: 4.89 MB (design 2.53),
about 1 055 s of CPU (design 0.29 h).

### 2.3 `s04_circular_motion` “Motion in a circle: the conical pendulum”

**The bench.** The steel bob of §2.2 on a thread from a stand; a paper circle of radius r on the table under the
suspension; a stopwatch and a light gate; a spring dynamometer (§4.1's instrument; until AB4-c a readout of the
computed tension with a stated division); for the FRP 10 demonstration «Направление скорости при движении по
окружности» the thread is burnt at a chosen moment and the bob flies on as a projectile (`core.mechanics.fly` with
drag, as S03).

**Watch**: “Twenty turns” (the bob circling, the radius shrinking by the air's drag: −2.39 % in 20 turns at r = 0.20 m,
L = 0.5 m, the mean period +0.114 %, *computed* (C)); “The thread is cut” (the bob leaves along the tangent: its path
from the run, not drawn).

**Explore**: “Conical pendulum” (time 0–30 s): L {0.3, 0.5, 1.0 m} × r/L {0.2, 0.4, 0.6} × bob {steel, wood} = 18
points; readouts T, v, r, h, the tension, m·4π²r/T² against mg·r/h. “Cut the thread” (time): r {0.10, 0.20 m} × the
moment {4 phases} × bob {2} = 16.

**Lab work** “Centripetal force” (the conical-pendulum lab): L {0.5, 1.0 m} × r {0.10, 0.15, 0.20, 0.25 m} × bob {2}
× timing {10 turns by hand, 20 by hand, light gate} = 48 points. The ways (*computed* (C), L = 0.5 m, r = 0.20 m,
steel): (1) h measured from the pivot to the paper, the bob 10 mm above it: mg·r/h −4.72 % against m·4π²r/T²;
(2) 20 turns timed from a start on the circle: the bob ends at r = 0.1952 m, so m·4π²r₀/T̄² is 0.23 % below mg·r₀/h₀;
(3) the dynamometer holding the bob at rest at the circle: held horizontally it reads mg·r/h = 0.28854 N, the
centripetal force the lab compares with m·4π²r/T²; held along the thread it reads the tension, 0.7214 N (*computed*);
(4) the right way: r and h at the bob's centre, the light gate, few turns.

**Notes after the implementation (S04, step W04 and review R-AB4a, 2026-12-20).** Built as §2.3 with the world's own
numbers: the 0.3 mm thread's drag (Sucker & Brauer, E-OSC) takes 26 % of the energy, so “Twenty turns” shows −3.22 %
in radius (the ball alone −2.39 %, as (C)) and the mean turn +0.152 % [useful]; the wooden ball −28.0 % (both the
quasi-steady model's in still air: the ball's wake met again each turn and the swirl are not modelled, a hypothesis of
6–50 % less drag after 20 turns [neutral]). Explore «Conical pendulum» 18 points and «Cut the thread» 16 as designed
(the cut during the first turn; the flight 2.8–9.5 cm, at 90.00–90.33° to the radius). Lab work: 48 points as
designed, the timing a control «Turns timed» {1, 10, 20} with the stopwatch and the gate on every point; a part 2
«The dynamometer» on the conical pendulum's atlas. The light gate, which §2.3 left without a geometry, is a vertical
beam through the ball centre's start position, from the paper to a receiver halfway up (the only placement neither the
spiralling ball nor the thread can strike); it times from the second turn (the ball starts in its beam) and loses the
wooden ball after 1–12 turns in the lab, keeping its last period [useful: a new way, 7]. The ways on the built atlas:
(1) «h to the paper» −12.3 % (the design's −4.72 % had the circling ball 10 mm above the paper; here the hanging ball
clears it by 10 mm, since the wooden ball sinks by up to 63 mm) [neutral]; (2) 20 turns: −0.35 % (steel, against h₀;
the design −0.23 % without the thread), −2.8 % (wood) [useful]; (3) the pull 0.2885 N, the tension 0.7210 N
[neutral]; (4) the gate's first period within 0.05 % (steel), 0.9 % (wood) [useful]; after 20 turns the steel ball's
gate still within 0.1 % on 7 of 8 set-ups: the period depends on h only; (7) the gate after the light ball has left
its beam: its kept period −1.7 … +6.5 % off. Budgets: 4.21 MB (design 0.80), 94–181 s of CPU on one core (design 0.04
CPU h) [neutral].

### 2.4 `s11_satellites` “Gravitation and satellites: Newton's cannon and the first cosmic velocity”

**The bench.** The Earth (the engine's GM_EARTH = 3.986004·10¹⁴ m³/s²; NASA's equatorial radius 6378.137 km and mean
radius 6371.000 km), a cannon on a 8.848 km mountain at the equator (no air: an idealisation, its size computed below),
real satellites (circular orbits at given heights; ISS-like 420 km, Hubble-like 530 km, GEO), the Moon (NASA: a =
0.3844·10⁶ km, GM 0.00490·10⁶ km³/s², revolution 27.3217 d), Jupiter's Galilean moons (JPL's mean elements, to be read).

**Watch**: “Newton's cannon” (speeds 4, 7, 7.8, 7.9, 9, 11.2 km/s in turn; *computed* (K): from the mountain a
horizontal shot at 7.0 km/s lands 5.77° (642 km) away, at 7.8 km/s 18.88° (2102 km), at 7.899 km/s it orbits with the
perigee 5.98 km above the equatorial radius; escape at 11.18 km/s from the mountain).

**Explore**: “Cannon” (time over the flight): speed {2, 4, 6, 7, 7.5, 7.8, 7.85, 7.9, 8.5, 10, 11.2, 12 km/s} × height
{8.848 km, 400 km, 35 786 km} × direction {east, west} = 72 points (the Earth's rotation adds 465.1 m/s eastward at the
equator, *computed* with the sidereal day 86 164.0905 s, *estimate*: not read); readouts the period, a, e, perigee and
apogee heights, the speed against √(GM/r).

**Lab work**: part 1 “Kepler's third law” (AP 1 2.9.B; AQA 3.7.2.4): the student times the orbits launched on Explore
and reads a on the screen's scale; T² against a³ with `line` → GM. Part 2 “Real satellites”: ISS-like (a 6798.1 km,
T 92.97 min), Hubble-like (95.24 min), GEO (a 42 164.17 km for one sidereal day), the Moon. The ways (*computed* (K)):
(1) the Moon's period from GM_E alone: 27.4519 d, +0.477 % from NASA's 27.3217 d; with GM_E + GM_M 27.2847 d, −0.135 %
(the rest is the Sun's perturbation and the mean elements: stated, not modelled); (2) v₁ at the equatorial radius
7905.37 m/s, at the mean radius 7909.79 m/s, from the mountain 7899.89 m/s: “7.9 km/s” to which radius; (3) a cannon in
air: a 10 kg iron ball at 7.9 km/s at sea level decelerates at about 4889 g and halves its speed in 0.165 s (*estimate*:
C_d 0.9 for a hypersonic sphere, not read): why the bench removes the air, said in the drawer.

*Notes after the implementation (steps E-SAT and W11, 2026-12-19; review R-a processed by PA1, 2026-12-20).*

* E-SAT, 2026-12-19: the design's (K) numbers reproduced by the engine (`lfphys/tests/test_newton_launch.py`): the
  cannon's arcs 0.7898–18.8830°, the orbits and escape at 7899–11180 m/s, v₁ 7905.37 / 7909.79 / 7899.89 m/s, escape
  11179.9 m/s, ISS-like 92.97 min, Hubble-like 95.24 min, the Moon 27.4519 d (+0.477 %) and 27.2846 d (−0.136 %; the
  design's 27.2847 d and −0.135 % differ in the last digit, review R-a S11-9). The closed form against the planar
  DOP853 within 4.6e-10° (the design: 5e-10°) and against DOP853 in the rotating frame within 1.1e-8°.
* The sidereal day, an *estimate* in §2.4, is now read: JPL's mean sidereal day 86164.09054 s; the equator's frame
  speed 465.10 m/s and the geostationary a = 42164.17 km stand.
* JPL's mean elements of the Galilean moons, «to be read» in §2.4 and Appendix B, are read (JUP365, 2000-01-01.5 TDB);
  their P column is the anomalistic period by its numbers [useful] (a reading, a hypothesis until a JPL document states
  it: `STATUS.md` V58 (ai)): Kepler's lab uses NASA's orbital periods (Kepler holds to 0.04 %, to 0.012 % with J₂); the
  moons' own masses change T by 13–39 ppm only.
* §2.4's Explore «Cannon» (speed × height × east/west): its speeds 7.5–7.9 km/s were chosen around the non-rotating
  v₁; with the rotation the threshold moves to 7434 m/s (east) and 8366 m/s (west) of ground speed [useful]: W11
  chooses the grid per direction.
* W11, 2026-12-19: Watch «Newton's cannon» moved to the North Pole: there the turning Earth's cannon flies the design's
  (K) conics exactly (arcs to 10⁻⁴°, 642.5 and 2102 km; 7.9 km/s orbits in 84.7 min; 11.2 km/s escapes with 0.79 km/s
  left) [useful]. The equator east/west is Watch's second recording and Explore's sites.
* Explore «Cannon»: 3 sites × 3 heights × 16 speeds (0, 2, 4, 6–12 by 0.5) = 144 points in place of 72; the thresholds
  per site (circular 7.434 / 7.900 / 8.366 km/s, escape 10.71 / 11.17 / 11.64 km/s from the mountain) each lie between
  two grid speeds; 2.74 MB (design 2.87) [neutral].
* Lab: part 1's ways measured: star clock 4π²/GM to 2·10⁻⁴, mountain clock at the equator +18.0 %, r_far³ −67.5 %;
  part 2: the Moon 1.22 % below the artificial satellites' line; part 3 (Jupiter's moons, added): GM_J to 10⁻⁴, the
  moons' own masses 0.4–4.7 divisions of the clock [useful].
* The cannon in air (way (3)): with the engine's quadratic drag law at the speed through the air (the ground speed),
  4891 g and 0.165 s at 7.9 km/s with the design's assumptions, an info check; the first build used the speed about
  the centre (review R-a S11-1) [error in earlier].
* PA1, 2026-12-20 (review R-a): grazing landings and orbits from 0–100 m and nearly parabolic orbits are reachable live;
  the conic is now exact there (S11-2) and the checks are conditioned on the event (S11-3); the Galilean moons'
  residue is mostly Jupiter's J₂ for Io and Europa, computed in the drawer; Callisto's rest open (S11-6) [useful].

---

## 3. Sub-batch AB4-b: optics (S34, S37, S38)

### 3.1 The engine

- **Surfaces in any pose** (`core.optics.rays`, extended): today the tracer is centred and sequential (spheres,
  planes, conics about z; «A ``mirror`` surface is an ideal reflector»). Added: a pose per surface (a vertex point and
  an axis direction: tilted and decentred planes, spheres and conics), so a prism's faces, a mirror on an optical disc
  and a mirror turned 10° are surfaces; a non-sequential trace (each ray to the nearest surface it meets, reflected or
  refracted by Fresnel's split into two rays down to a power floor, as the ghost paths do now), so the optical disc's
  mirror, a prism's internal reflections and a flask's concentric shells are traced as they are. The prism of §3.3 is
  prototyped in `ab4_optics.py` (a 2-D vector Snell through two tilted planes: the closed-form minimum deviation within
  2.4·10⁻¹⁵ rad, *computed*). S35 of AB3 needs the same.
- **Real metal mirrors**: a mirror surface with a complex index (aluminium, silver, gold of `core.optics.materials`;
  a protective SiO₂ or MgF₂ layer by `interfaces.stack`): r_s, r_p with their phases on the two fields each ray already
  carries; the back-silvered mirror as glass + metal.
- **Imaging with mirrors** (`core.optics.imaging`, extended): today «image_planes takes systems without mirrors»;
  added: screens on the reflected side (the sense reverses), a screen beside an off-axis object (a real concave-mirror
  bench tilts the mirror) and the screen's own shadow on the incoming light.
- **Gratings** (`core.optics.gratings`, new, core): the rigorous coupled-wave analysis of 1-D periodic profiles
  (lamellar, sinusoidal and blazed by slicing; TE, TM) for transmission and reflection, the orders' efficiencies;
  tests: energy conservation and reciprocity to round-off, the scalar limit d ≫ λ (amplitude grating η_m = q²
  sinc²(mq), phase grating η_m = J_m(φ)², *computed* in (G): η₁ = 0.1013 for q = ½, η₀ = 0 at φ = 2.405), a published
  benchmark (Moharam et al. 1995, to be read in step E-GR), and a second method: `core.em.fdtd` with Bloch boundaries
  on the same profile. λ/d is 0.38 at 600 lines/mm and 632.8 nm (*computed*): there scalar theory is not enough.
- **Data** (step E-DATA, each source read and its values quoted as `sources/materials_2026-11-18.md`): soda-lime float
  glass (the plane mirror's glass; N-BK7 is the stand-in in this design), a borosilicate (the flask's wall; a constant
  1.473 here, *estimate*), SCHOTT colour filter glasses (internal transmittance tables), a polariser sheet's k₁(λ),
  k₂(λ), a colour chart's spectral reflectances (licence checked), lamp lines (Hg, Na, He from NIST's atomic spectra
  database, wavelengths and relative intensities as printed).
- **Tests**: the posed tracer against the centred one on centred systems (bit for bit where the poses are trivial),
  against closed forms (a prism's minimum deviation; a plate's lateral shift; Coddington's astigmatic foci, *computed*
  here to the printed digits); the coatings against `interfaces.stack`; imaging with a mirror against the étendue's
  closed form as in EX3; the gratings as above.

*Note after the implementation (step E-RP, 2026-12-21/22; review R-AB4b-RP processed 2026-12-22).* The first three
bullets of §3.1 are built as designed (`core.optics.rays`: `Pose`, `PosedSurface`, `Scene`, `trace_scene`, `Coating`,
`plate`, `prism`; `core.optics.imaging.image_screens`, `Screens`) and every test of §3.1 on them is met: the posed
tracer gives the centred trace bit for bit with trivial poses on systems without stops (points, directions, optical
and group paths; the power factor within 6e-16, complex against real fields; with an iris to round-off, 1.8e-15 mm);
the prism's minimum deviation within 3.3e-15 rad for five glasses and seven lines (the prototype's 2.4e-15), the
spreads of (P) to the printed digits and N-SF66's h and g lines totally reflected at d's incidence; a plate's lateral
shift to 1e-13 mm; Coddington's foci of the tilted sphere to < 1e-8 mm (the printed digits of (M)); the coatings
against `interfaces.stack` to 1.7e-14, and (R)'s reflectances and the back-silvered mirror's 5.284 / 87.621 / 4.195 %
and 2.977 mm reproduced; a flask's concentric shells against the closed-form sum to 2e-14 rad and (B)'s 46.132° and
42.946°; imaging with a mirror against the étendue as EX3. Beside the design: (1) [useful] the screen's shadow is
exact for any screen position (the light a screen intercepts is removed with its descendants), so one trace serves a
whole strip with the shadow; (2) [neutral] the concave mirror's image of a uniform picture (300 → 150 mm) is 1.07 %
dimmer than the paraxial étendue says: the centroids' magnification is 0.53 % larger at the paraxial plane (spherical
aberration), as EX3's lens (+0.2 %); (3) [useful] a protective film's thickness changes protected aluminium's R at 550
nm from 91.57 % (bare) to 83.92 % (95 nm SiO₂) or 91.71 % (180 nm): S34 needs a stated thickness or band; (4)
[neutral] edges, stops and a mirror's back absorb (no scattering); semi-transparent and AR coatings are not modelled;
(5) [neutral] cost 6–8 µs per ray for one mirror and 40 screens, about 31 µs for a back-silvered plate (shared CPUs):
W34 measures its budget; (6) [error in earlier] (review R-AB4b-RP, S-1) the launch aims at the entrance's bounding
sphere, so the light passing beside the entrance was sampled only in a margin of that cone and landed as a ring (2.4 %
of a lens's image on a 120 mm window): only the light that first meets the entrance is now followed, and the picture's
direct light on the screens is not included (a world adds it by the exact view factor where nothing stands between);
(7) [error in earlier] (S-2, N-5) a metal mirror chain now ends at the floor, and a total reflection is no longer a
ghost (`E_ghost` holds the light of partial Fresnel reflections: a prism used as a mirror forms the main image).

*Note after the implementation (step E-GR, 2026-12-22; review R-GR processed the same day).* `core.optics.gratings` is
built as §3.1 says, with `theories.approx.thin_gratings` for the scalar values; `core.em.fdtd` needed no change (its
periodic sides with a Bloch phase and the slab TF/SF existed). Measured (`lfphys/sources/gratings_2026-12-22.md`):
energy to 3.0e-14 and reciprocity to < 1e-11; the scalar limit reached as d/λ grows — the design's η₁ = 0.1013 (q = ½)
by aluminium strips to 4e-5 at d/λ ≥ 20, η₀ = 0 at φ = 2.405 to 4e-6 of ΣT at d/λ = 20, the blaze on the scalar side;
the FDTD at second order in the cell (3e-3…1.1e-2 at 40 cells per period, falling 2.5–4.7 per halving to 160 cells;
4e-5…2.6e-4 at 320, the size of the FDTD's own energy defect). [weakens] Moharam et al. 1995 (the benchmark named
here) could not be obtained; Maystre & Popov's integral-method tables (4.4, 4.6) and Granet's lamellar metal (via
Demésy et al.'s Table 5.1, both columns: R0 in p light, R₋₁ in s light in the Littrow mounting) replace it: reproduced
to 5e-7–4e-4; a metal relief in p light (Table 4.4's TM) converges slowly in N (4e-4 / 4e-3 at 1001 orders with 40
slices; stated). [error in earlier, review R-GR] The first texts said that relief «does not converge», that Table
5.1's TE column was not reproduced and that efficiencies at a Rayleigh anomaly are «not defined»; all three were wrong
and are corrected (the anomaly now returns the continuous limit). [useful] S38's gratings computed (model profiles, §9
Q5): at 600 lines/mm and 632.8 nm the scalar values fail by tenths and s ≠ p (a sinusoidal N-BK7 relief's T₁ 0.425 /
0.368 against 0.339; a lamellar phase grating's T₀ 0.04–0.05 against 0; an amplitude grating's «missing» second order
0.008–0.012); at 100 lines/mm within the 4 % Fresnel loss. §5's «RCWA per wavelength (an estimate of 2 min a point)»:
measured on one core 0.003–0.5 s per wavelength and polarisation for the 100–600 lines/mm model gratings, 5–6 s for LD
469 98 (80 lines/cm, 989 orders) [useful].

*Note after the implementation (step E-DATA, 2026-12-21/22, and its review's processing).* The data of §3.1 are read
and quoted (`lfphys/sources/optics_data_2026-12-21.md`): soda-lime glass by Rubin's formula with the κ of the report's clear glass
(the stand-in N-BK7 of §3.2 is no longer needed; the clear glass's absorption, 4 mm: 98.0 % at 550 nm, 93.7 % at 650
nm, adds to «the silver through the glass 87.62 %»); the borosilicate wall by SCHOTT's BOROFLOAT 33 indices and
DURAN's n_d 1.473 (the flask's 1.473 *estimate* is DURAN's printed n_d; the band 1.4714–1.4735 for §3.3's flask);
SCHOTT's filter glasses RG610 (red), VG9 (green), BG25 (blue; BG12 is out of production), GG495 (yellow), 200–1200 nm;
a polariser sheet's k₁, k₂ (Knight Optical POL-HN38-R): [error in earlier] §3.4's *estimate* k₂ 0.0012 is 44 times the
real sheet's 2.7·10⁻⁵ at 633 nm, so «two crossed 0.091 %» becomes 0.0021 %, and a third sheet at 45° passes 5.24 %,
not 5.08 % (set by k₁ for this sheet; of the change, k₂ +0.34 and k₁ −0.17 points); the colour chart's 24 colours (Liu
et al., CC BY 4.0, an SG chart; X-Rite's, BabelColor's and the CIE's tables are not usable); the lamp lines: §3.1's
«wavelengths and relative intensities as printed» became the air wavelengths of the Hg, Na, He, H lines the benches
use with strength classes of this project's own (NIST's SRD terms forbid reproduction without permission; a world
drawing a lamp's spectrum takes its relative line strengths from these classes or states them as its assumption);
[error in earlier] §3.4's diode laser: LD's own (471 791, 471 792) is 635 nm, not 650 nm. Open items:
`STATUS.md` V59.

### 3.2 `s34_mirrors` “Mirrors: the law of reflection, plane and curved mirrors”

**The bench.** An optical disc (a protractor of 1° divisions) with a three-slit ray box on S36's lamp; mirrors: a
front-surface aluminium mirror, a back-silvered glass mirror of 2, 4 or 6 mm, a gold mirror; a concave and a convex
spherical mirror of clear diameter 50.8 mm and R = 200 mm (a catalogue size; aluminium), a paraboloid of the same focal
length for comparison; S36's backlit picture and screen for the concave mirror's image; a glass plate for the FRP lab
«Изучение характеристик изображения предмета в плоском зеркале.» (the plate as a semi-mirror, a second candle behind
it).

**Computed for this design** (`ab4_optics.txt` (R), (M)):

| quantity | value |
|---|---|
| normal reflectance at 450 / 550 / 650 nm | aluminium 92.21 / 91.57 / 90.57 %; silver 98.02 / 98.30 / 98.98 %; gold 40.83 / 79.23 / 95.87 % (its colour) |
| at 45°, unpolarised (s, p at 550 nm) | aluminium 91.17 % (93.99, 88.35); silver 98.23 %; gold 79.07 % |
| a back-silvered N-BK7 plate (stand-in), 4 mm, 45°, 550 nm | the front surface 5.28 %, the silver through the glass 87.62 %, the next ghost 4.195 %; the two images 2.977 mm apart (2 mm: 1.488; 6 mm: 4.465; at 10°: 0.68 mm for 3 mm) |
| the concave sphere, a parallel beam on axis | the focus moves toward the mirror by 0.0313 mm at h = 5 mm, 0.504 mm at 20 mm, 0.816 mm at the rim (exact rays = the closed form \|R\|/(2 cos u) − \|R\|/2 within 1.4·10⁻¹⁴ mm); RMS spot 105.5 µm at the paraxial focus, 35.1 µm at the best plane 0.545 mm nearer; Airy radius 1.32 µm |
| the paraboloid | a perfect focus on axis (0 within round-off) |
| off axis, the stop at the mirror | tangential and sagittal foci 99.6195 / 100.3820 mm at 5°, 98.4808 / 101.5427 mm at 10°, 93.9693 / 106.4178 mm at 20° (= Coddington's f cos a, f / cos a to the printed digits); the astigmatic difference 0.76, 3.06, 12.45 mm |

**Watch**: “A flash in the mirrors” (S36's pulsed lamp on the disc: the light front reaching the mirror, reflected,
the ghost from the glass's front surface arriving first; the time is the light's, as S36's flash).

**Explore**: “Law of reflection” (static; the disc): mirror {front aluminium, back-silvered 4 mm, gold} × incidence
{0°, 10°, …, 80°} = 27 points; the reflected rays and their brightness, the ghost. “Image in a plane mirror” (axis
over the screen's position, S36's strip; the eye of S36 sees the virtual image): picture distance {50, 100, 200 mm} ×
mirror {front, back-silvered 2 / 4 / 6 mm} = 12. “Concave and convex mirror” (axis over the screen's position, S36's
strip): mirror {sphere, paraboloid, convex sphere} × picture distance {60, 150, 200, 300, 500 mm} × tilt {0° with the
screen's shadow, 10° off axis} = 30.

**Lab work**: part 1 “Angle of reflection” (FRP 9 lab): the disc's protractor; the ways: the angle read from the
mirror's face instead of the normal (90° − α), the ray's edge instead of its centre (a slit's 2 mm ray), the back-silvered
mirror's two reflected rays (which one is «the» ray: the brighter, from the silver, 87.6 % against 5.3 % at 45°).
Part 2 “Image in a plane mirror” (FRP 9 lab): the glass plate and a second candle; the ways: the plate's two images
(its two faces), their spacing growing with the plate and the angle (*computed* above), the image distance read from
the plate's front face instead of its middle. Part 3 “The focal length of a concave mirror” (AP 2 13.2.A.4, «may be
approximated»): a far object; the ways: the full aperture's best focus 0.545 mm nearer than R/2 (spherical aberration),
an iris halves it (computed by the world), the mirror turned 10° to keep the screen out of the beam gives two foci
3.06 mm apart (astigmatism: “the sharpest image” depends on whether lines run across or along).

*Note after the implementation (step W34, 2026-12-22/23; review R-S34 processed by P34, 2026-12-23).* S34 is built as
§3.2 designs it, with these changes: (1) [error in earlier] Lab part 3's «an iris halves it»: an iris of half the radius
brings the best focus within a quarter of the shift (spherical aberration ∝ h²; at 3 m 0.51 → 0.13 mm; 0.54 mm at
infinity, the design's 0.545); (2) [neutral] the turned mirror's two foci at 3 m are 3.30 mm apart (RMS spots;
near-axis 3.28 mm), the 3.06 mm of (M) being the parallel beam's; (3) [neutral] the plane mirror's Explore is on the
mirror bench turned by 10° (the reflected light beside the picture) rather than the disc, the eye of S36 not composed
with a mirror (`STATUS.md` V59 (g), (bj)): the virtual images are located by near-axis rays' lines; (4) [useful] Lab
part 2 (the glass plate) computes the parallax of two eyes: the second candle seen through the plate appears nearer,
so the no-parallax place is 100.7–102.7 mm behind the front face for the candle 100 mm before it (99.2–99.9 mm from
the plate's middle over the six set-ups: the design's «read from the front face instead of its middle» is a computed
way, and neither reading point gives a for every plate) — views 15° and 30° (at 45° a far candle is seen beside a
200 mm plate); (5) [weakens → settled] straight, the 60 mm card stops all the light at every position: «Concave and
convex» keeps one straight point per mirror with the readouts saying so (the design's «0° with the screen's shadow»
lesson, 3 of the screen's 18 points); (6) [neutral] the plane mirror's strip uses 512 rays per pixel and its dim far
patches are held to ≤ 1 % of the strip's white at 8² (S36's 3 % relative not reachable there); (7) [useful] Lab part
1b's law: the back-silvered mirror's two rays are farthest apart at 49.0° for every thickness; (8) budget: 1.58 MB and
2.00 h of CPU against §5's 2.46 MB and 4.77 h; the CI estimate 34 min of the record job (within §5's 72–143).

### 3.3 `s37_dispersion` “Dispersion: the prism, the spectrum, colour and the rainbow”

**The bench.** S36's lamp (a 2856 K black body) behind a slit (0.2–2 mm); 60° prisms of fused silica, N-BK7, N-F2,
N-SF11 and N-SF66 (the engine's data); an achromat-free lens (S36's N-BK7) to image the slit on a screen at 1 m (Newton's
arrangement); a second, inverted prism (recombination); line lamps (Hg, Na; E-DATA); SCHOTT colour filters (E-DATA);
coloured papers (a colour chart's patches, E-DATA); a water drop in sunlight and a round flask of water in the lamp's
light.

**Computed for this design** (`ab4_optics.txt` (P), (B)):

| quantity | fused silica | N-BK7 | N-F2 | N-SF11 | N-SF66 |
|---|---|---|---|---|---|
| n_d | 1.45846 | 1.51680 | 1.62005 | 1.78472 | 1.92286 |
| minimum deviation at d (587.56 nm) | 33.644° | 38.647° | 48.197° | 66.343° | 88.070° |
| set at d's minimum: h – r (404.7–706.5 nm) spread | 1.218° (21.3 mm at 1 m) | 1.537° (26.8 mm) | 3.873° (67.7 mm) | 10.249° (180.8 mm) | the h line is totally reflected (n_h 2.00920: n sin 30° ≥ 1); F – C 11.639° |
| F – C spread | 0.567° | 0.710° | 1.676° | 4.001° | 11.639° |
| a 1 mm slit at 1 m spans | 19.4 nm | 15.6 nm | 6.8 nm | 3.0 nm | 1.3 nm |

The closed form and the vector trace agree within 6.7·10⁻¹⁶ rad for every line of the four lower-index glasses and
within 2.4·10⁻¹⁵ rad for N-SF66 (its g line is totally reflected at d's incidence). The rainbow (water at 20 °C by IAPWS
R9-97): the primary bow at 40.567° (400 nm), 41.834° (550 nm), 42.440° (700 nm) from the antisolar point, 1.873° wide;
the secondary at 53.621°–50.238°, 3.382° wide; Alexander's band 9.497° at 550 nm. **A flask is not a drop** (*computed*,
a concentric-shell trace; the wall 1.5 mm on a 40 mm water sphere, n_glass = 1.473 constant, *estimate*): the bow formed
by the reflection at the glass–air surface (9.05 % of the light at the bow ray) lies at 42.946° at 550 nm, the one at the
water–glass surface (0.371 %) at 46.132°, against the drop's 41.834°; with the wall's thickness → 0 the trace gives the
drop's angle (41.834°), its check. [useful] The school demonstration of the rainbow with a flask shows a bow about 1.1°
wider than a raindrop's, by the wall: a hypothesis until E-DATA's borosilicate index is used.

**Watch**: “Newton's experiment” (the lamp, the slit, the prism, the spectrum forming on the screen as the light
arrives; the second prism recombining it to white).

**Explore**: “Prism” (static): glass {5} × incidence {30°, 40°, 50°, d's minimum, 70°} × light {lamp, Hg lines} = 50;
the spectrum on the screen (an image), the rays per colour, the deviation readouts, the Fresnel losses. “Colours and
filters” (FRP 9 lab): filter {none, red, green, blue, yellow} × object {white, red, green, blue paper} = 20; the colour
seen computed from the spectra (CIE 1931, `tools.colour`). “Rainbow”: {drop, flask} × {primary, secondary, both} ×
{white, a line} = 12.

**Lab work**: part 1 “Observing dispersion” (FRP 11 lab; FRP 9 «Опыты по разложению белого света в спектр»): the
deviation of the lamp's lines, n(λ) by the minimum deviation, two prisms; the ways: not at the minimum (turn the prism:
the deviation grows by a computed amount), a slit too wide (the colours overlap: 15.6 nm per mm for N-BK7 at 1 m), the
angle read on the screen without the prism's position. Part 2 “Colours through filters” (FRP 9 lab): the ways are
which filter, which paper, under which light (the computed colours; no judgement).

*Note after the implementation (step W37, 2026-12-22; review R-AB4b-S37 processed by P37, 2026-12-23).* S37 is built as
§3.3 says with these changes: Explore «Prism» is an axis over the table's angle (10 points × 62 positions) instead of 50
static points; the rainbow's orders are an overlay and its third control is the wall's index band (9 points); lab part 2
reads the slit's width on the mercury and sodium yellow pairs (dip of light between the lines); the way «the angle read
on the screen without the prism's position» is not built; lab part 1 turns only over the angles at which all four lines
reach the screen (the browser harness measures an axis step at both ends: `STATUS.md` V59 (am)); the two prisms of the
recombination stand nearly in contact (2 mm of air on the d ray), the slit 2 mm, so that the colours fall together
(white with coloured edges; 100 mm apart they only displaced the spectrum by 4.8 mm [error in earlier]). Computed by the
world: (P) reproduced (δ_min within 10⁻¹⁵ of the closed form, the spreads to the printed digits, N-SF66's h trapped at
every angle, its g leaving only at grazing incidence beside the screen; the spectrum 404.7–656.3 nm on the screen 19.6,
24.8, 63.2, 170.1 mm); the design's «a 1 mm slit at 1 m spans 15.6 nm (N-BK7)» shows as the Hg yellow pair (2.1 nm)
resolved only at 0.1 mm through N-BK7, with the iris's diffraction (about 0.05 mm on the screen) computed; the sodium
doublet at the optically thin 2 : 1 with the band to 1 : 1; (B) reproduced (the drop's bows = Descartes within
3.3·10⁻⁸; the flask with E-DATA's band n_d 1.4714–1.4735: 42.946–42.960° against 41.834°, 1.112–1.126° [useful], the
design's hypothesis confirmed for its 1.5 mm wall, while 1 and 2 mm walls give 0.729° and 1.507°: the wall's thickness,
not its index, decides it — a hypothesis for a real flask until its wall is measured); the colours of SCHOTT's filters
under a 2856 K lamp agree with SCHOTT's printed illuminant-A coordinates within 0.005 (0.0004 with the CIE's tabulated
functions; the engine's fit takes the rest). [weakens] §5's estimate for S37 (0.08 CPU h, 1.81 MB) became 0.88 CPU h and
1.48 MB (the white-light prism points, their refinement near total-reflection edges and the diffraction).

### 3.4 `s38_wave_optics` “Interference, diffraction and polarisation of light”

**The bench.** A He-Ne laser (632.8 nm) and a red diode laser (650 nm nominal: its sheet read in E-DATA); LD's
diaphragms 469 85 («Slit width b: 0.20 mm Slit spacing g: 0.25/ 0.50/ 0.75/ 1.00 mm») and 469 86 («Slit width b: 0.20
mm Slit spacing g: 0.25 mm No. of slits: 2, 3, 4, 5, 40»), the ruled grating 469 98 («Number of lines/ Grating constant:
80 cm -1 / 125 µm»), gratings of 100, 300 and 600 lines/mm (amplitude and phase profiles: a maker's profile where
printed, else a stated model profile); a screen at 1–2 m with a ruler; a soap film in a frame; two and three polariser
sheets; an N-BK7 plate at Brewster's angle.

**Computed for this design** (`ab4_optics.txt` (G), (T), (Z)): Young's fringes 2.531 mm (632.8 nm, g 0.25 mm, 1 m) …
5.200 mm (650 nm, 2 m); with b = 0.20 mm and g = 1.00 mm the single slit's zeros fall on every fifth order (g/b = 5: the
closed form's missing orders, which the world's computed pattern shows or not); gratings at 632.8 nm:
100 lines/mm k = 1 at 3.628°, x/L gives λ +0.20 % (k = 3: +1.85 %); 300 lines/mm k = 1 +1.85 %; 600 lines/mm k = 1 at
22.314°, x/L gives λ +8.09 %, only two orders; in white light orders 2 and 3 overlap from 300 lines/mm on. The soap
film (water, normal incidence): R(550 nm) 0.05 % at 5 nm («black»), 7.88 % at 100 nm, 0.07 % at 200 nm (purple
#4e0062 in 6504 K light), the colours repeating and fading above 1 µm (grey at 3 µm); the same films under the lamp's
2856 K light are warmer (e.g. 100 nm #ac7c41 against #858684). Polarisers (*estimate* k₁ 0.76, k₂ 0.0012, an H-sheet's
typical values): one passes 38.06 % of unpolarised light, two crossed 0.091 % (ideal 0), a third at 45° between them
5.08 % (ideal 12.5 %); the engine's Jones matrices equal Malus's closed form for every angle. N-BK7's Brewster angle
56.634° at 550 nm (R_s 15.60 %); at 50° the reflected light is 93.8 % polarised.

**Watch**: “The analyser turns” (an analyser rotating once in 10 s behind a polariser: the light following k₁cos² +
k₂sin² with the real sheet; a third sheet inserted at 45°: the light returns).

**Explore**: “Slits” (static, exact scalar diffraction of LD's slits, `core.optics.aperture_fields`): laser {2} ×
diaphragm {469 85: 4; 469 86: 5} × screen {1, 2 m} = 36; “Gratings” (static): grating {469 98, 100, 300, 600 lines/mm} ×
light {He-Ne, diode, lamp} × profile {amplitude, phase} = 24 with the orders' efficiencies (RCWA); “Soap film” (axis over
the thickness 0–1500 nm): light {6504 K, 2856 K} × angle {0°, 45°} = 4; “Polarisers” (axis over the analyser's angle):
sheets {2, 3} × sheet {ideal, H-sheet} × light {laser, lamp} = 8, plus the Brewster plate.

**Lab work**: part 1 “The wavelength of a laser” (FRP 11 demonstration «Определение длины волны лазера»; AQA RP 2): a
grating, L, the orders' positions → λ; the ways: x/L for sin θ (+8.09 % at 600 lines/mm), the distance between the ±1
orders taken for x, L to the grating's holder instead of its face (computed by the world), the diode laser's nominal
650 nm taken as known. Part 2 “Young's slits” (AQA RP 2): w = λD/s over ten fringes; the ways: counting fringes across
a missing order (g/b = 5), the slit width taken for the spacing. Part 3 “Malus's law” (FRP 11 «Наблюдение поляризации
света»): the readings against cos²; the ways: an ideal sheet assumed (the crossed light 0.091 %, the third sheet 5.08 %
not 12.5 %), the lamp's light through the sheet's k₁ taken as 1.

*Note after the implementation (step W38, 2026-12-22; review R-S38 processed 2026-12-23).* `s38_wave_optics` is built as
§3.4 with these changes. (1) The lasers: LD's diode 471 791 is 635 nm (E-DATA) and the He-Ne is LD 471 830 (its
instruction sheet: 0.48 mm, 1.7 mrad, TEM00, 500 : 1), both as Gaussian beams 0.20 m before the diaphragm. [useful] The
He-Ne's beam (0.29 mm) lights LD 469 85's 1.00 mm pair with 0.63 % of its power; the diode lights about eight of
469 86's 40 slits. (2) The orders shown are those leaving the plate's back face (`STATUS.md` V59 (p)); 600/mm's +3 is
trapped. (3) [weakens] The aluminium lines need a window of at least ±80 orders: the default window leaves up to
9.9·10⁻³ against ±400 in p light; at ±80 the change is ≤ 8.7·10⁻⁴ at the lasers' lines, ≤ 1.7·10⁻³ over 400–700 nm.
(4) [neutral] x/L for sin θ is +8.05 % on the bench (the plate's millimetre moves the spot 0.15 mm in; 1/cos θ − 1 =
8.09 %). (5) [weakens] «w = λD/s over ten fringes» with b = 0.20 mm and the diode: ten fringes on one side are seen only
by an eye that sees 0.3 % of the centre (the 0.75 mm pair at 2 m, the 1.00 mm pair), across the centre ten spacings or
more with g ≥ 0.50 mm (0.3 %, 1 %) or g ≥ 0.75 mm (3 %); the fringes counted are not consecutive orders, so λ from the
last one counted is −3.9 … +59.8 % off; the bench offers the first fringe (−20.4 … −0.5 %) and the last one seen with
the count, and shows the counts at 0.3, 1 and 3 %. (6) The polarisers: [error in earlier] «k₂ 0.0012» replaced by the
real sheet (E-DATA): two crossed 0.0021 % with the laser along the polariser (the sheets' k₁k₂), 0.0049 % in the
lamp's light; three crossed 5.72 % of the lamp's light (ideal 12.5 %); [neutral] the laser straight into the analyser
(added) shows its own 100 : 1 setting the minimum, 0.75 % (`STATUS.md` V59 (ac)); the Brewster plate stands at one angle,
Brewster's for 550 nm (56.6°), drawn reflecting the light. (7) Lab parts 1 and 2 are axes over the screen's distance
(`RULES.md` §10); the «L to the holder» way rests on an assumed 15 mm offset (10–20 mm: −0.88 … −1.72 % at 600/mm); the
diode units 630/635/640 nm are an assumption of ±5 nm. (8) Measured: 0.89 MB (design 2.34), 592 s of CPU (design
0.93 h); the soap film's colours of (T) reproduced. (9) With the lamp orders 2 and 3 overlap at every period
(2·700 nm > 3·400 nm), not only from 300 lines/mm on [error in earlier, minor].

---

## 4. Sub-batch AB4-c: induction and simple machines (S31, S08)

### 4.1 The engine

- **`core.em.induction`** (new, core; §1.2): magnets as equivalent surface currents (A_φ of current loops by
  `core.elliptic`'s K and E, Gauss–Legendre along the magnet; *computed* in (F): the flux through a small coaxial circle
  equals πr²B_axis of the finite solenoid's closed form within 1.04·10⁻³ at r/z = 0.025 (the next term in r²), the far
  flux the dipole's within 1.5·10⁻³ at 0.5 m; a square of equal area within 1.4·10⁻⁴ far away), the flux through square
  turns as ∮A·dl (LD's coils), a coil's linkage table Ψ(z) or Ψ(θ) with its error, the EMF and the force i·∂Ψ/∂z in one
  ODE with the circuit (`theories.approx.circuits`) and the body (`core.mechanics`), eddy currents in a thin
  axisymmetric wall K = σ∫∫(∂Φ/∂z)²/(2πr) dr dz (*computed* in (P): the dipole's thin-wall closed form 45μ₀²m²σw/(1024a⁴)
  against its own quadrature within 3·10⁻⁴, the truncated range) and in a ring (its R and L closed forms); the ledger.
  Tests: Maxwell's mutual inductance of coaxial circles, `magnetostatics.square_mutual` (Neumann) for square turns,
  the dipole and solenoid limits, ∫ε dt = N ΔΦ (*computed* within 1.6·10⁻⁴: the table's finite differences), the energy
  balance, a published falling-magnet measurement (to be read in step E-IND).
- **`core.mechanics.rigid`** (new, core): planar rigid bodies on a fixed axis (a lever with its own mass and centre
  of mass), the pivot's Coulomb friction (a pin of radius r_p, μ_p: a friction torque, so equilibrium is a band,
  *computed* (L): ±1.0 mm of arm for 1 N loads on a 2 mm pin at μ 0.2, *estimate*), ropes over pulleys with their mass
  and axle friction, a block on an incline with static and kinetic friction and stick–slip as events, a cart's rolling
  resistance; the energy ledger (useful work, friction's heat).
- **Instruments**: the spring dynamometer (its range, division, error, its own spring and hook weight: a reading that
  depends on how it is held); for S31 the engine's Fluke 87V (its display's one-pole lag) and TDS2002B; schematic kinds
  for a magnet, a ring on a pivoted bar and a pipe (`schematic.js`, one step as F-S4).
- **Data**: the magnet's grade (NdFeB N42: a seller's sheet with Br's band; *estimate* 1.30 T here), the pipe's alloy
  (copper Cu-DHP for plumbing tubes, its conductivity from a sheet; *estimate* 41–52 MS/m here), aluminium tube 6060;
  friction coefficients of wood on wood and felt (a read handbook's band).

*Note after the implementation (step E-IND, processed by P-IND after review R-IND, 2026-12-23).*
`core.em.induction` is built as §4.1 says. Added: the sheet's B_r and the axial dΨ/dz exactly rather than by
differences; `MagnetCoil` in `theories.approx.induction_circuit` (the core may not import the circuit's elements);
the reciprocity integral as the second method for any pose; a **diametrically magnetised cylinder**
(`DiametricCylinder`: K = M × n̂ on its side *and its end faces*, where M is tangential and the current is not
zero) for §4.2's generator; **Lenz's rings** (the ring on a pivoted bar the moving body, the magnet on a hand's
prescribed path, the tilted pose exact, the ledger in the lab frame) (`lfphys/sources/induction_2026-12-23.md`).

**Tests.** All of §4.1's tests are met: Maxwell's M 10⁻⁹; `square_mutual` 10⁻⁷; the solenoid with its r⁴ term
2·10⁻⁶; the dipole limit within 3·10⁻³ at 0.5–0.8 m; ∫ε dt = −ΔΨ 10⁻⁵; the ledgers 10⁻⁸; the thin- and thick-wall
dipole forms; the published fall: Levin et al. 2006 (the conductivity each case implies, 46.4 / 51.5 / 57.6 MS/m, and
the order of one, two and three magnets). Mutants: the review's 34 of 34, E-IND's 26 of 26, the processing's 29 of 30 (the survivor equivalent).

**(C), (L), (P) reproduced** to within 0.15 % (the prototype's finite differences: the design's K/σ grid gives
−3.3·10⁻⁴). **Wound vs square turns** (§6 row 8): +0.12 to +0.15 % in Ψ(0).

**[error in earlier] (G).** For the device §4.2 describes (a diametric Ø15 × 30 spinning about its own axis at the
coil's face + 10 mm + its radius) the cosine is exact and the place is clear of the casing, but the axial magnet's
flux taken for it is 9.3 % (562 15) / 8.8 % (562 13) high: the EMF amplitudes are 0.67 / 2.66 V (562 15, 5 / 20
rev/s; the table's 0.73 / 2.91 V) and 0.17 / 0.68 V (562 13), into a short 0.28 / 1.02 A (562 13; the table's 0.30 /
1.11 A). A magnet tumbling about a diameter is a different bench (not a cosine; it would strike the casing at this
place).

**[error in earlier] The 15 × 2 tube** cannot take a Ø12 magnet and is not in the EN 1057 catalogue read. The
15 × 1.5 tube takes the Ø10 × 20 magnet.

**Data** (§9 Q8): N42 B_r 1.29–1.32 T (supermagnete), 1.30/1.33 T (Eclipse); the axial Ø15 × 30 mm magnet from ALB
Materials, 39.761 g (nominal); a diametric Ø15 × 30 not yet found at a seller; Cu-DHP 43–49.3 MS/m (DKI, Aurubis,
Wieland, CDA); EN AW-6060 31–38 MS/m.

*Note after the implementation (step E-RIG and its review R-RIG, 2026-12-23).* `core.mechanics.rigid`,
`core.data_friction` and `theories.models.instruments_mechanical` are built (`lfphys/sources/rigid_2026-12-23.md`;
review `reviews/archive/2026-12-23_internal_AB4-E-RIG/`): the pivot's friction as the friction circle of a pin (ρ =
rμ/√(1+μ²) for a line contact; a run-in bearing ×4/π, a fitted pin ×π/2: idealisations, none a bound), the lever's band
and its motion stopping in the band, sheaves with mass, inertia and axle friction in any rope geometry, the fixed and
movable pulley (also pulled at an angle), n + n tackles and the Atwood machine, the incline's steady pulls, and the
block dragged through the dynamometer's spring along the board or at an angle above it, with stick and slip as events;
every function against a closed form or a second method (the stick–slip period within 3·10⁻¹² of its closed form, the
ledgers within 10⁻¹¹; the review's 50 and the processing's 56 mutants caught where they apply, the builder's 37 too but one now equivalent).
§4.3's numbers: the movable pulley's 0.7358 N / 66.7 % and 96.2 % and the incline's efficiencies reproduced; [neutral]
«63.3 % with 5 % axle loss» is the end of the estimate 0–5 %: with LD 340 911's 4 mm plug pin taken as the journal and μ
0.2–0.4 (both assumed) the axle adds +1.05 to +2.52 % at 50 g (66.0–65.0 %); [neutral] the lever's ±1.00 mm lies within
the contacts' ±0.981 (line) to ±1.540 mm (fitted). Data read: LD's precision dynamometers 314 141 / 314 161 (±0.5 % of
the maximum, 10 cm scale, zero slide up to +2 cm; zeroed as used), FIPI's school dynamometers (4 N in the 2015 frontal
kits, 1 N and 5 N in 2026, the tasks' ±0.1 N = the textbook's ±0.05 N plus half a division), LD's lever, pulleys,
weights and trolleys, PASCO's wood-and-felt block; [weakens] wood on wood and wood on felt from one class measurement of
both (0.28/0.17 and 0.29/0.22, felt the rougher; no method or spread printed), the wood band from every value read
(0.25–0.62 / 0.17–0.48), the felt band assumed; no maker's scale length, moving masses, pulley masses or rolling
resistance (assumptions with bands). [useful] For W08: the dynamometer's peak at the start lies k(A − Δ) above the
start's reading (+18 % at 5 cm/s for 110 g on wood), the block slides by itself from 20° on both surfaces, a dynamometer
zeroed hanging reads low by w held horizontally, and both slanted ways (a movable pulley pulled at an angle, the drag at
an angle above the board) are computed.

*Note after the implementation (step F-S5 and the processing of its review, 2026-12-23).* The schematic's kinds are
built in `schematic.js` as F-S4's were, for both worlds of AB4-c, not only S31's three: the circuit element `coil` (LD's
coil in section, ⊗/⊙ by its winding sense and the current computed) and eleven bodies without pins — `magnet` (turned
by the frame's `phi` for the generator), `tube`, `ring_bar`, `lever`, `masses`, `pulley` (or a block of sheaves for the
2 + 2 tackle), `rope`, `incline` (wood or felt), `block`, `dynamometer` and `dimension` (the Lab's arms, h and l) — each
drawn from the world's sizes in metres at the layout's `scale.m` and its pose from the frame's `state.bodies` (angles in
radians), the drawing placed over every body's stated travel (`travel_m`, `travel_rad`) and every dynamometer's full
range, so the frames' motion stays on the canvas (`visualizations/RULES.md` «AB4-c's bodies»). Lenz's rings are seen
from above (the ring's current said as flowing on its top away from or toward the pivot); the magnet's poles are greys
with letters (NdFeB is plated; LD/UK and Russian school colours disagree). Every text, arrow, glyph and colour a student
reads is decided by the pure `bodyView` and pinned by Node tests (the review's 71 mutants and their successors, F-S5's
42 and the processing's 42 all killed); the existing circuit worlds draw pixel for pixel as before. The engine's angle
conventions (E-RIG's `Pull.direction`, `Tackle.pull_angle`, `Incline.steady_pull`, `Bar.com`, E-IND's
`rotation_table` θ) are mapped onto the schematic's in RULES' table; the worlds W31 and W08 apply it. The design's 0.5
agent-day covered S31's kinds; S08's were added in the same step because nothing drew them.

### 4.2 `s31_induction` “Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator”

**The bench.** LD's coils 562 13, 14, 15 (the engine's printed N, R, L and EX4's winding geometry: a square bore of
half-side 22.91 mm, 70 mm long), an NdFeB cylinder magnet Ø15 × 30 mm (*estimate* Br 1.30 T; 39.8 g), the TDS2002B
with a P2220 probe and the Fluke 87V (EX3, EX4), “Lenz's rings” (two aluminium rings on a pivoted bar, one closed and
one cut: dimensions and alloy from a maker's sheet, step W31), a copper plumbing tube 15 × 1 mm and 15 × 2 mm, an
aluminium tube and a plastic one, a magnet Ø12 × 12 mm and Ø10 × 20 mm for the tubes, and for the generator the magnet
spinning about a diameter before a coil, driven by a motor at 5–20 rev/s.

**Computed for this design** (`ab4_induction.txt` (C), (L), (P), (G)):

| quantity | value |
|---|---|
| flux linkage at the coil's centre (562 13 / 14 / 15) | 17.97 / 36.26 / 72.62 mWb·turns; the steepest dΨ/dz 0.334 / 0.681 / 1.366 Wb/m, 36 mm from the centre |
| pushed through 562 15 at 0.1 / 0.3 / 1.0 m/s | EMF peaks ±136.6 / ±409.7 / ±1365.5 mV; the area of each lobe 72.39 mV·s = NΔΦ at every speed |
| the 87V's display (one pole, 80 % in 100 ms) on those pulses | 96 % / 81 % / 49 % of the peak |
| dropped from rest 10 / 20 cm above the coil's centre | entering lobe −1.546 / −2.453 V, leaving lobe +2.238 / +2.942 V (×1.447 / ×1.200: faster), areas −68.94 and +72.18 / −72.18 and +72.18 mV·s (from 10 cm the magnet starts within the coil's field: Ψ(0) − Ψ(start) 68.96 mWb) |
| shorted, pushed at 0.3 m/s (562 13 / 14 / 15) | peak current 166.6 / 81.5 / 43.1 mA, peak braking force 55.5 / 55.4 / 58.7 mN, heat 4.03 / 3.98 / 4.21 mJ: the force hardly depends on N (the same copper); 2.3 × the magnet's kinetic energy, so the hand pushes |
| a magnet falling in a copper tube (wall 6.5–7.5 mm) | Ø12 × 12 mm: terminal 4.20–5.95 cm/s over σ 58–41 MS/m (the dipole formula 3.02–4.27 cm/s), 1 m in 16.8–23.8 s; Ø10 × 20 mm: 9.51–13.45 cm/s (dipole 2.61–3.69: the dipole overestimates the braking 3.6 ×); wall 2 mm: 2.60–3.67 cm/s; μ₀σvw 3·10⁻³–7·10⁻³ (quasi-static holds); the terminal speed reached in 3–14 ms |
| the generator (*estimate*, the diametric magnet as the axial one turned) | 562 15, 10 mm from its face, 5 / 20 rev/s: 0.73 / 2.91 V amplitude; 562 13: 0.18 / 0.73 V, into a short 0.30 / 1.11 A |

**Watch**: “Faraday's experiment” (the magnet pushed into 562 15 and pulled out: the scope's trace, the 87V's display
lagging; the ledger: the hand's work into the coil's heat when it is closed); “The slow fall” (the same magnet through
a plastic and a copper tube side by side).

**Explore**: “Magnet and coil” (time): coil {562 13, 14, 15} × motion {pushed 0.1, 0.3, 1.0 m/s, dropped from 10, 20
cm} × pole {N first, S first} × circuit {open on the scope, closed through the 87V's mA input} = 60. “Lenz's rings”
(time): ring {closed, cut} × magnet {in, out} × speed {2} = 8: the bar's rotation computed from the ring's current. “Pipe”
(time 0–20 s): tube {copper 1 mm, copper 2 mm, aluminium, plastic} × magnet {2} = 8. “Generator” (time): coil {562 13,
562 15} × speed {5, 10, 20 rev/s} × load {open, 10 Ω, short} = 18; the torque the motor must give.

**Lab work**: part 1 “Value and direction of the induced current” (FRP 8 lab): pole × direction × speed × coil, read on
the scope and on the 87V; the ways: the display's reading of a fast pulse (49 % at 1 m/s), the scope's ground on the
other terminal (the sign), the speed doubled and the peak doubled but the lobe's area unchanged (NΔΦ: the right
comparison). Part 2 “EMF and the rate of change of flux” (FRP 11 demonstration): the peak against v → a line through 0;
the drop's unequal lobes (×1.45 from 10 cm). Part 3 “Magnetic braking” (Lenz): the fall time over 1 m against the tube;
the ways: the dipole formula for a long magnet (3.6 × off), the plastic tube's free fall.

*Note after the implementation (steps W31 and P-31, 2026-12-23/24).* `s31_induction` is built as §4.2 says on E-IND's
engine, with these changes. (1) [error in earlier] The generator's magnet: no seller of a diametric Ø15 × 30 mm N42
was found; the bench spins ALB Materials' ALB-D8X0DIA (12.7 × 25.4 mm, diametric N42), so (G) is recomputed for it: Ψ₀
13.665 / 3.460 mWb, 0.43 / 0.86 / 1.72 V (562 15) and 0.11 / 0.22 / 0.43 V (562 13) at 5 / 10 / 20 rev/s; the loads
are open, 10 Ω with the 87V's mA input and a short through its A input (632 mA, 1.00 mN·m for 562 13 at 20 rev/s); at
these frequencies the 87V's manual gives its AC readings no accuracy, which the bench says. (2) [error in earlier] The
tubes are E-IND's: copper 15 × 1.0 and 15 × 1.5 (no 15 × 2), Lemvigh-Müller's aluminium 15 × 1.0, RS PRO's acrylic 22
× 16; the Ø12 magnet is refused in the 12.0 mm bore. (3) The closed circuit is the 87V's mA input (1.8 Ω), not a
short: 12.11 / 36.31 / 119.7 mA in 562 15 at 0.1 / 0.3 / 1.0 m/s; the open circuit is the scope and the 87V's volts (5
MΩ). (4) Reproduced [useful]: the display's 96 / 81 / 49 % (on the 87V's MIN MAX, the first lobe; the second lobe's
MAX reads 76 / 30 % at 0.3 / 1.0 m/s), the lobe's area at every speed (72.49 mV·s), the drop's ×1.447, the dipole's
×3.7 for Ø10 × 20 (×3.9 in 15 × 1.5, ×1.4 for Ø12 × 12). (5) [error in earlier, processed by P-31] Lenz's rings are
Labbox's device as its photograph shows it: one strip with the rings curled under its ends, the arm 52.5 mm (the
printed 160 mm read as the overall length), I = 535 g·cm² (1067 at skale.ru's 75 mm); the ring pushed away has turned
the bar 4.6° (0.2 m/s) or 1.0° (1.0 m/s) when the hand stops, and the bar coasts on to 51° in 10 s, braked by the
ring's own current; pulled out it follows to −31.5°, where the computed table ends: the size of the turn is a
hypothesis until a real bar is weighed. (6) Lab work has a fourth part (the drop's lobes, §4.2's «Part 2» second way)
on its own atlas; part 4 «Magnetic braking» is on Explore «Pipe»'s atlas. (7) Budget: 3.46 MB and 295 s of CPU against
§5's 1.89 MB and 1.09 h (the tables made once offline, ~6 min, as S46's).

### 4.3 `s08_simple_machines` “Simple machines: the lever, pulleys and the inclined plane”

**The bench.** A lever bar with holes (its mass and the pivot pin's radius from a maker's sheet, step W08), slotted
masses, spring dynamometers (the FRP's school 4 N one or LD's precision dynamometers: their range, division and error
read in step E-RIG), a fixed and a movable pulley (their mass and axle friction: *estimate* 20–50 g and 0–5 % here), a
board as an incline with a wooden block and a cart.

**Computed for this design** (`ab4_mechanics.txt` (L), *estimate* parameters): a movable pulley of 50 g with a 100 g load
needs 0.7358 N, not 0.4905 N: η 66.7 % (63.3 % with 5 % axle loss), 96.2 % with a 20 g pulley and 500 g; an incline's η
= sin α/(sin α + μ cos α): 41.4 % at 10° and 80.0 % at 45° for μ = 0.25, 33.5 % and 74.1 % for μ = 0.35.

**Watch**: “Pulled up the incline” (the block dragged by the dynamometer: the reading jumps at the start (static
friction) and wavers (stick–slip), computed with the dynamometer's own spring).

**Explore**: “Lever” (static): loads {2} × arms {6} × pivot {centre, off centre} = 24 + the friction band. “Pulleys”
(static): {fixed, movable, block-and-tackle 2 + 2} × load {4} × pulley mass {2} = 24. “Incline” (time 0–10 s): angle
{10°, 20°, 30°, 45°} × surface {wood, felt} × load {3} = 24.

**Lab work**: part 1 “Equilibrium of a lever” (FRP 7, FRP 10 labs); part 2 “Work with pulleys” (FRP 9 lab); part 3
“Efficiency of an incline” (FRP 7 lab). The ways (to be computed in W08): the dynamometer held at an angle (F cos φ),
the lever's own weight with the pivot off centre, the pulley's mass forgotten (η 66.7 % read as «friction»), the
dynamometer read at the jerk of the start (static friction), the incline's height and length taken from the board's
ends rather than the block's path.

*Note (E-RIG/R-RIG, 2026-12-23):* with the read friction (0.28/0.17 wood, 0.29/0.22 felt)
the block slides by itself at 20°, 30° and 45° on both surfaces: the bench holds it with the dynamometer's spring
(`Incline.drag`'s default start).

*Note after the implementation (steps W08 and P-08, 2026-12-23/24).* S08 is built as §4.3 with these changes. (1)
[useful] The lever is 3B Scientific's 1008539 (1 m, 0.458 kg, 21 holes 50 mm apart, a ball bearing fastened in any
hole), whose own sheet asks for the arm's weight with the bearing in the last hole: the design's «pivot off centre» on
a real kit; the bearing's starting torque assumed (2 mN·m, band 0–5). (2) [neutral] The lever's grid is load {100,
200 g} × arm {0.10, 0.15, 0.20, 0.25, 0.30, 0.40 m} × the bearing {middle, last hole} (24); Lab part 1 an axis over
the dynamometer's angle (0–40°). (3) [neutral] «Pulleys» is {fixed, movable, 2 + 2} × load {100, 200, 300 g: FIPI's
three} × pulley mass {20, 50 g} = 18 (the design's 24 had a fourth load no kit of the bench has); the 2 + 2 tackle is
four LD 340 911, drawn as one movable block of two sheaves; each pulley's mass is split into a 10 g sheave (5–20 g) and
its frame, which hangs on the movable sheave's axle (review R-W08 F-6). (4) [useful] Every way of §4.3 computed on the
built atlas and quoted as the instruments read (STATUS V60 (ad)): F at φ with F·l·cos φ constant within the reading;
the arm's own moment 2.23 N·m as an intercept; the pulley's mass read as «friction» (0.8 N: 61 % read, 65.3 % run: the
axle takes 2.1 %; the design's 0.7358 N / 66.7 % for a 50 g pulley without the axle's friction and without the frame on
the axle); the jerk (η 68.8 % against 78.6 %); the board's ends (+11.3 % at 10°); plus two of the zero (η 109 % over a
fixed pulley; along a 10° board 0.3 against 0.4 N, 63.7 % against 47.8 %). (5) [neutral] §4.3's «Incline» with the
read friction: 50.9–85.5 % (wood), 44.5–82.0 % (felt), against the design's 41.4–80.0 % for μ 0.25; the block slides
down by itself from 20° (above 15.6°), held by the spring; at 10° it holds by itself and the spring carries only the
dynamometer's parts. (6) [weakens] With the 110 g block alone the school 4 N does not resolve felt from wood (0.7 N on
both at 30°). (7) Budget: 2.23 MB and 18 s of CPU against §5's 1.12 MB and 0.04 h.

---

## 5. Atlases and budgets (`RULES.md` §10: a point 150 kB, an atlas 6 MB, a world 12 MB as targets)

*Estimate* (`ab4_budgets.txt`): each atlas's points × the kB and CPU per point of a measured analogue (the local
recordings' `index.json`: S03's Explore 7.1 kB and 0.07 s a point, S36's strip 42.0 kB and 297 s, u34's orbits 79.8 kB,
u35's Explore 9.9 kB, S32's Explore 13.0 kB and 44 s; RULES §10's S27 Explore 9.0 kB) or of a timing made by the script
on the engine (an S12 pendulum point of 60 s with drag 0.82 s of CPU; one resonance frame to its steady state 2.35 s).

| world | MB (largest atlas) | CPU h | CI wall at `--jobs 4` (×1 – ×2 of this host) | the dearest part |
|---|---|---|---|---|
| s12 | 2.53 (0.65) | 0.29 | 4–9 min | “Resonance”: 9 × 41 steady states |
| s04 | 0.80 (0.29) | 0.04 | 1 min | — |
| s11 | 4.22 (2.87) | 0.01 | < 1 min | “Cannon”: 72 orbit paths |
| s34 | 2.46 (1.26) | 4.77 | 72–143 min | the concave mirror's strip (S36's imaging) |
| s37 | 1.81 (0.75) | 0.08 | 1–2 min | — |
| s38 | 2.34 (0.72) | 0.93 | 14–28 min | RCWA per wavelength (an *estimate* of 2 min a point) |
| s31 | 1.89 (0.78) | 1.09 | 16–33 min | the coupled transients; the linkage tables once (6.5 min, measured here) |
| s08 | 1.12 (0.48) | 0.04 | 1 min | — |
| **all** | **17.2** | **7.25** | each world its own matrix entry | |

Every world under 12 MB and every atlas under 6 MB with room (*estimate*); every world well within the record job's
340 min. The site grows by about 17 MB (its budget 600 / 900 MB). The world steps measure and replace these numbers.

## 6. What stays an idealisation (drawer and STATUS)

| # | where | what | status |
|---|---|---|---|
| 1 | s12, s04 | a thread's diameter and drag correlation; a bob's density for wood; the reaction time's model | stated with bands |
| 2 | s12 | LD's springs' own mass and initial tension (not printed) | assumptions with their computed sensitivity (§2.2 ways 8, 9) |
| 3 | s12 | the damping disc's C_d (a published flat-disc value, to be read) | stated |
| 4 | s11 | no air (its drag computed and shown); the Earth a sphere of GM (no J₂); the Moon's mean elements | stated |
| 5 | s34 | lamps and pictures as S36's; N-BK7 for a mirror's glass until E-DATA reads soda-lime glass | stated |
| 6 | s37 | a flask's glass index; the colour chart's patches as printed; the eye's colour as CIE 1931 (no adaptation) | stated |
| 7 | s38 | a grating's profile where no maker prints it (a stated model profile); scalar diffraction for LD's slits (b/λ ≥ 300, error stated per point); a polariser sheet from its sheet | stated |
| 8 | s31 | a magnet's uniform magnetisation (no demagnetisation spread); square turns without the corners' rounding (*computed* 1.4·10⁻⁴ for a far field, near it measured by E-IND); the pipe's quasi-static eddy currents (μ₀σvw checked per point) | stated |
| 9 | s08 | Coulomb friction with one μ_s and μ_k per pair of surfaces (a band); ropes inextensible; pulleys as rigid discs | stated |

## 7. Risks

| # | risk | what it costs | mitigation |
|---|---|---|---|
| 1 | the posed, non-sequential tracer (AB4-b) touches `core.optics.rays`, on which S36 rests: any change of its centred path re-keys S36 (4.4 h of CPU) | S36 re-recorded in CI (~1.1 h wall) | the posed surfaces as a new code path; the centred path's results bit for bit (a test on S36's built atlas points) |
| 2 | RCWA for school gratings needs profiles that makers seldom print | the gratings' efficiencies become a model's | LD 469 98 is ruled (an amplitude grating); others with a stated model profile and the scalar comparison shown; §9 Q5 |
| 3 | data not obtainable (a colour chart's licence, a polariser sheet's curves, soda-lime glass) | a part of a bench | that part is not built: no invented curves (§9 Q6) |
| 4 | the thread's drag model is a correlation outside its range near the turning points (Re → 0) | the damping's share | the Stokes limit of the correlation checked; the band shown |
| 5 | the mutual `related` links re-key the existing worlds | their re-recording | one integration commit per sub-batch (§9 Q7) |
| 6 | AB3 (S35, S29, S30) is not built yet, and AB4-b/c build engine parts AB3 needs | AB3's designs must reuse, not fork | `core.optics.rays`' posed surfaces and `core.em.induction` designed for S35, S29, S30 too; recorded in `PLAN.md` at each integration |
| 7 | the owner's three days | AB4 is about 56.5 agent-days (§8) | AB4-a alone is about 13; it ships first |

## 8. Implementation order (sub-batches of at most three worlds)

Steps by separate agents (Docker, `--memory` ≤ 8g, `LFPHYS_NO_GPU=1`, containers `lf-ab4-<step>-*`, never port 8479 or
`lf-viz`, stop by name, no e-mail in requests, every value read and quoted from its source; shared files
load-merge-sorted-written; reviews only of what is new, each by an agent who wrote none of it).

**AB4-a (first): S12, S04, S11.** Why first: the least new engine for the most value — one new module on existing,
reviewed parts (§2.1), no framework change, minutes of CPU (§5), and nine FRP labs and demonstrations plus AQA RP 7 and
AP 1 units 2 and 7 covered; its engine (`oscillators`) is also the base of S08's dynamics and of a later Pohl's wheel.

| step | owns | after | done when | agent-days |
|---|---|---|---|---|
| E-OSC | `core/mechanics/oscillators.py`, `theories/models/drag_cylinder.py`, tests | now | §2.1's tests; a read cylinder correlation and a read disc C_d quoted | 2.5 |
| E-SAT | `theories/approx/newton.py` (landing, launch frame), `core/data.py` (NASA's and JPL's values with their sources), tests | now | the conic's landing against DOP853; the data quoted | 0.5 |
| W12, W04, W11 | their folders | E-OSC (W12, W04), E-SAT (W11) | every way of §2 asserted on the built atlas; budgets measured | 3 + 1.5 + 2 |
| R-a, P-a | `reviews/2026-xx-xx_internal_AB4a/` | the worlds | every finding fixed or rejected with evidence | 1.5 + 1 |
| I-a | `planned.json` (anchors), `news.json`, READMEs EN/RU, `STATUS.md`, `PLAN.md`, `LAYERS.md`, this design's notes after the implementation | P-a | full suites green; the site built and checked | 1 |
| **AB4-a** | | | | **≈ 13** |

CI for AB4-a: three matrix entries of about 1–9 min of wall (§5).

**AB4-b: S34, S37, S38** — E-RP (posed surfaces, non-sequential tracing, coatings, imaging with mirrors; 4), E-GR
(RCWA with the FDTD check; 3), E-DATA (§3.1's data; 2), W34 (3.5), W37 (3), W38 (3.5), R-b and P-b (3 + 2), I-b (1.5):
**≈ 25.5** agent-days; CI: S34 72–143 min, the others under 30 min.

**AB4-c: S31, S08** — E-IND (`core.em.induction`; 4), E-RIG (`core.mechanics.rigid`, the dynamometer; 3), F-S5 (the
schematic's magnet, ring and pipe; 0.5), W31 (3.5), W08 (2.5), R-c and P-c (2 + 1.5), I-c (1): **≈ 18** agent-days; CI
under 35 min each.

**In all ≈ 56.5 agent-days.** Order: AB4-a → AB4-b → AB4-c, each delivered and reported to the owner (in Russian, the
status per item) before the next; inside a sub-batch the engine steps in parallel, then the worlds in parallel. The
site is deployed only on the owner's go.

## 9. Questions, the integrator's recommendation first (decided under the owner's delegation of 2026-12-19)

1. **AB4's composition.** *Recommendation: eight worlds, one per plan id (§1.1); S32 closed by s32 + s46 (no world);
   M5's remainder is `core.em.induction` in AB4-c (§1.2).* Alternative: fold S04 into S12 (saves one world's
   scaffolding, about 1 agent-day; loses S04's own anchors and card).
2. **The order.** *Recommendation: AB4-a (S12, S04, S11) now; AB4-b (S34, S37, S38) next; AB4-c (S31, S08) last.*
   Alternative: AB4-b first (more novelty, but 4 + 3 + 2 agent-days of new optics engine before any world).
3. **S12's forced oscillations.** *Recommendation: a motor-driven LD spring with a damping disc in air or water (§2.2;
   the resonance's sharpness then depends on the drive, computed); LD's torsion pendulum 346 00 («Natural frequency:
   0.5 Hz approx.», an «Eddy-current brake: max. 2 A») only after M5, as a later world.*
4. **The thread's drag.** *Recommendation: build `theories.models.drag_cylinder` in E-OSC from a read correlation
   (*estimate* here: the thread nearly doubles a steel bob's damping), the thread's diameter a stated band 0.2–0.5 mm;
   if no correlation can be read, the thread is drag-free and the drawer says the damping is understated.*
5. **S38's gratings.** *Recommendation: RCWA (`core.optics.gratings`) in AB4-b with the FDTD as its second method;
   LD 469 98 as an amplitude grating; 100, 300 and 600 lines/mm with a maker's printed profile if E-GR finds one, else
   a stated model profile (marked in the drawer) beside the scalar values.*
6. **New data for AB4-b** (soda-lime and borosilicate glass, SCHOTT colour filter glasses, a polariser sheet, a colour
   chart, lamp lines). *Recommendation: one step E-DATA, each source read, quoted and its licence checked; a part whose
   data cannot be obtained is not built (no invented curves); N-BK7 stays the labelled stand-in for a mirror's glass
   until soda-lime glass is read.*
7. **`related` links to existing worlds.** *Recommendation: the new worlds link each other at once; the reciprocal
   links with `s36_lenses`, `u35_optics_bench`, `u34_orbits`, `u32_double_slit`, `u44_mie_scattering`,
   `s46_oscillating_circuit` and `s03_projectile` are made in one integration commit per sub-batch, accepting those
   worlds' re-recording in CI (S36's the dearest, about 1.1 h of wall); the planned ids already listed (`u34` → S11,
   `s36` → S37, `u35` → S35) stay valid while `planned.json` keeps the entries.*
8. **S31's magnet and tubes.** *Recommendation: an NdFeB N42 cylinder of a named seller with its Br band shown as a
   band (as constantan's TCR in EX4), copper plumbing tube with Cu-DHP's conductivity band from a read sheet; no school
   bar magnet without published data.*


**Decided 2026-12-19 by the integrator** under the owner's delegation of the same day (`AGENTS.md` §1: «продолжай
делать все по плану без остановок, у тебя есть 3 дня, если будут проблемы, то принимай решения сам»; the owner may
override any of them): questions 1–8 as recommended. AB4-a starts now, its engine steps (E-OSC, E-SAT) in a snapshot of
the repository while RB1's R03 is integrated in the working tree, their files brought in after R03's commit; under the
same delegation a sub-batch is deployed when its CI passes (§8's «only on the owner's go» is suspended for the
delegation's three days), and reported to the owner with the status per item.

---

## Appendix A. Computations made for this design (2026-12-19)

| script | output | what | CPU |
|---|---|---|---|
| `ab4_mechanics.py` | `ab4_mechanics.txt` | (P) the pendulum's period by K(m) against DOP853 and the series; a real bob's corrections; g by WGS 84 at four latitudes; air damping of bobs and thread; the g lab's ways. (S) a spring's own mass (x tan x against a chain and Richardson) and initial tension. (F) forced oscillations with a disc damper: harmonic balance against DOP853. (C) the conical pendulum and its decay over 20 turns. (L) pulleys, incline, lever friction (*estimate* parameters). (K) v₁, satellites, the Moon, Newton's cannon (conic against DOP853), the air's drag | ~1 min |
| `ab4_optics.py` | `ab4_optics.txt` | (R) coatings' reflectance, the back-silvered mirror. (M) a concave sphere and paraboloid by exact rays; Coddington's foci. (P) prisms of five glasses (closed form against a vector-Snell trace). (B) the rainbow by Descartes on IAPWS water; a flask's wall by a concentric-shell trace. (T) soap-film colours. (G) slits and gratings, scalar efficiencies. (Z) polarisers (Jones against Malus), Brewster | ~1 min |
| `ab4_induction.py` | `ab4_induction.txt` | (F) a magnet's flux by A_φ of loops against the dipole and solenoid limits. (C) LD coils' linkage tables, EMF pushed and dropped, the display's lag. (L) Lenz's force in shorted coils. (P) a falling magnet's eddy braking in tubes against the dipole formula. (G) a spinning magnet's EMF (*estimate*) | 6.5 min |
| `ab4_budgets.py` | `ab4_budgets.txt` | the atlases' sizes and CPU from measured analogues and two timings | seconds |
| `quotes_check.py` | `quotes_check.txt` | every «…» of this document searched in the downloaded texts and `AGENTS.md`, `audiences_2026-11-12_plan.md` | seconds |

## Appendix B. Sources checked for this design

The list with URLs and sha256 prefixes is `explore_AB4_2026-12-19/sources_checked.txt`; the texts themselves are kept
outside the repository. Read and used: the FRP OOO 7–9 and SOO 10–11 «Физика» (базовый уровень, 2025); AQA 7408
specification v1.3; the College Board's AP Physics 1 and AP Physics 2 course and exam descriptions; PhET's model notes
(*Pendulum Lab*, *Masses and Springs*, *Gravity and Orbits*, *My Solar System*, *Kepler's Laws*, *Balancing Act*,
*Faraday's Law*, *Faraday's Electromagnetic Lab*, *Geometric Optics*, *Bending Light*, *Wave Interference*); LD
Didactic's shop pages 352 07, 352 08, 352 10, 352 11, 352 12, 346 00, 346 39, 469 85, 469 86, 469 97, 469 98, 510 12,
510 48, 510 50; NASA's Earth and Moon fact sheets. Not obtained or not read (named for the steps; no value taken):
the IB guide; a cylinder-drag correlation and a flat disc's C_d (E-OSC); JPL's mean elements of the Galilean moons
(E-SAT); Moharam et al. 1995 (E-GR); soda-lime and borosilicate glass data, SCHOTT's filter glass tables, a polariser
sheet's curves, a colour chart's reflectances, NIST's lamp lines (E-DATA); a falling-magnet measurement, an NdFeB
seller's sheet, Cu-DHP's conductivity sheet (E-IND); friction handbooks and a dynamometer's sheet (E-RIG); Thorlabs'
pages (the server returned a script page to an automated client).
