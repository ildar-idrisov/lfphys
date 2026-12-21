# Oscillators and cylinder drag: sources, checks and computed numbers — 2026-12-19 (AB4 step E-OSC)

Purpose: the record behind `core.mechanics.oscillators` and `theories.models.drag_cylinder` (AB4 design
`explore_AB4_2026-12-19_design.md` §2.1, questions 3–4 decided as recommended). For each source: where it was read
(sha256 of the downloaded file, first 16 hex digits), what was checked and how. Every file was downloaded with a generic
user agent and no e-mail or personal identifier in the request and kept outside the repository; text PDFs were
converted with `pdftotext -layout`, scanned pages were read as rendered page images. Status per item: CHECKED (against
the source's own text, table or printed numbers) / SECONDARY (read in a second-hand print; the original not read) /
STATED (an idealisation of this engine, with its computed size). Tags as in `../../AGENTS.md` §3 rule 11.

## 1. A cylinder in cross-flow: Sucker & Brauer's correlation — SECONDARY

Source read: H. Martin, «The generalized Lévêque equation and its use to predict heat or mass transfer from fluid
friction», Invited Lecture, Proc. 20th National Heat Transfer Conference, UIT, Maratea, Italy, 27–29 June 2002, pp.
21–29 (KIT repository, `publikationen.bibliothek.kit.edu/1000034868`, sha256 dd57984454c003a4). Quoted:

- the legend of Fig. 7 («drag coefficient of a cylinder vs. Reynolds number»): «cD =6.8/Re^0.89 +1.96/Re^0.5 +
  +(1.18-1/(2500/Re+Re/1100))», labelled «cD-Sucker&Brauer»; the figure's Re axis runs from 10⁻¹ to 10⁷;
- eq. (18): «cF=xS(6.8/Re^0.89)+1.96/Re^0.5+ +xN (1.18-1/(2500/Re+Re/1100))» and «The original drag coefficient
  (Sucker and Brauer [19]) is cD=cF (from eqn. (18), with xS=1, xN=1)»; «the „constant" term for the Newton range
  (10³ <Re< 10⁵)»;
- ref. [19]: «D. Sucker and H. Brauer, Fluiddynamik bei querangeströmten Zylindern, Wärme- und Stoffübertragung, vol.
  8, pp. 149-158, 1975» (doi:10.1007/BF01681556 by Crossref; the paper itself is paywalled and was not read).

Used as `cd_cross` on 0.1 ≤ Re ≤ 10⁵ (refused above), written as 0.0004 Re/(1 + Re²/2.75·10⁶), which equals
1/(2500/Re + Re/1100) identically (test: 10⁻¹⁴). The design's White correlation 1 + 10 Re^(−2/3) (an *estimate*, not
read) is not used.

## 2. Lamb's Oseen formula for a cylinder — CHECKED

Source: H. Lamb, *Hydrodynamics*, 4th ed., Cambridge 1916, the Internet Archive's scan `hydrodynamics02lambgoog`
(PDF sha256 e3df62ab982790f3; its text layer 644bad797af9cecd), Art. 343, p. 606, eq. (15), read on the page image:
«The final value for the resistance per unit length is therefore 2πμC = 4πμU / (½ − γ − log (½ka))», «subject, as in
the case of Art. 340, to the condition that ka, or Ua/2ν, is to be small», «Thus for ka = 1/10 we find 4·31μU, and,
for ka = 1/20, 3·48μU» (the tests reproduce both printed values: 4.306 and 3.479). As a drag
coefficient on the diameter, C_D = 8π / (Re (½ − γ − ln(Re/8))). Sucker & Brauer's correlation lies 3.05 % above it
at Re 0.1 and 13.2 % at Re 0.01 (Lamb's is only the leading term): the stated band of the thread's drag at small Re.

## 3. White's tables: the disc broadside and the cylinder's plateau — SECONDARY (a scan of the book's tables)

Source: F. M. White, *Fluid Mechanics*, 3rd ed., McGraw-Hill, Tables 7.2 and 7.3, reproduced as scans in C. Wassgren's
notes for Purdue ME 309 («The following is from White, F.M, Fluid Mechanics, 3rd ed, McGraw-Hill.»),
`engineering.purdue.edu/~wassgren/teaching/ME30900/NotesAndReading/LiftAndDrag_Reading.pdf` (sha256
345b5859a7d269b7), pages 975–976 read as images: Table 7.3 «Drag of Three-Dimensional Bodies at Re ≥ 10⁴», «C_D based
on frontal area», «Disk: … 1.17»; Table 7.2 «Drag of Two-Dimensional Bodies at Re ≥ 10⁴», «Elliptical cylinder: …
1:1 … Laminar 1.2, Turbulent 0.3». `CD_DISC` = 1.17 with `RE_DISC` = (10⁴, ∞); the correlation of §1 lies 8.8 % below
1.2 at Re 10⁴ and 2.1 % below at 10⁵ (a rounded table value against a correlation). The disc's 1.17 is a steady-flow
value: a run reports the share of a disc's work done below Re 10⁴ and the Keulegan–Carpenter number (§6).

## 4. Added masses and Stokes's oscillating sphere — CHECKED

Lamb 1916 (§2's scan), read on the page images:
- Art. 102 4°, p. 132, eq. (20): «2T = 8/3 ρa³U²», «The effective addition to the inertia of the disk is therefore 2/π
  (= ·6366) times the mass of a spherical portion of the fluid, of the same radius.» → `Disc.added_mass` = 8ρa³/3.
- Art. 68, after eq. (5) (the text layer; its symbols garbled, the words clean): «… be the mass of fluid displaced by
  unit length of the cylinder. This result shews that the whole effect of the presence of the fluid may be represented
  by an addition M' to the inertia per unit length of the cylinder.» → a rod's added mass (C_A = 1 in cross-flow).
- Art. 356, p. 635, eq. (26): «X = −⁴⁄₃πρa³(½ + 9/(4βa)) dU/dt − 3πρa³σ(1/(βa) + 1/(β²a²)) U», «The first term gives
  the correction to the inertia of the sphere. This amounts to the fraction ½ + 9/(4βa) of the mass of fluid
  displaced, instead of ½ as in the case of a frictionless liquid (Art. 92).» (β² = σ/2ν, Art. 356) →
  `stokes_sphere` (the fraction and the friction coefficient 3πρa³σ(1/(βa) + 1/(β²a²))), a band for the bob's added
  mass (the engine's C_A = ½ follows `particle`, Magnaudet, Rivero & Fabre 1995).

## 5. Checks of the engine (tests; measured on the snapshot)

| check | reference | tolerance | measured |
|---|---|---|---|
| period from 5° to 170° (a rod above 90°), from the light-gate and turning-point events | (2π/ω₀)·2K(m)/π, `core.elliptic` | 2·10⁻⁹ | ≤ 1.2·10⁻¹¹ to 120°, 6.5·10⁻¹⁰ at 170° |
| conical pendulum, small bob in vacuum | T = 2π√(h/g), tension mgL/h | 10⁻¹⁰ | 10⁻¹⁵ |
| conical pendulum of the steel bob, 10 laps | its own closed-form rate; radius and tension constant | 10⁻¹⁰, 10⁻⁹ | 1.2·10⁻¹², 1.3·10⁻¹¹ |
| spherical swing | the vertical angular momentum conserved | 10⁻⁹ | — |
| buoyancy and added mass, air and water | the vacuum swing rescaled in time by √((I+I_A)G_vac/(I·G)) | 10⁻⁷ in angle | — |
| the same as numbers | steel +115 ppm, wood (700 kg/m³) +1292 ppm (design (P)) | 1 ppm | 115.1, 1291.5 |
| the bob's drag, 10° at 1 m | the design's own script: 9.894° after 10 periods | 0.002° | 9.8938° |
| the drag's work | the energy lost (ledger) and the power's quadrature | 10⁻⁷, 10⁻⁶ | — |
| tension | the bottom (m l w² + m g) and the turning points (m g cos θ₀) | 10⁻⁹ | — |
| x·tan x = m_s/M | a chain of 200 and 400 masses with Richardson | 5·10⁻⁹ | 2·10⁻¹² |
| the m_s/3 rule | the design's (S): 1.050·10⁻⁴ at m_s/m = 0.1, 6.616·10⁻³ at 1 | 0.2 % | 1.050·10⁻⁴, 6.616·10⁻³ |
| a pulled start in time (40 modes) | chains of 100 and 200 masses with Richardson | 10⁻⁷ of the pull | 4·10⁻⁸ at 3 s |
| initial tension F₀ = 0.20 N, k = 10 N/m | the design's k = mg/x: +68.8 % at 50 g, +25.6 % at 100 g | 10⁻³ | as designed |
| harmonic balance, a 10 cm disc in air | DOP853 to the steady state (60 periods from the HB state) | 10⁻⁵ | 2.5·10⁻⁷ |
| the same with a coil of 50 g (6 modes), at the peak and at 0.7 f₀ | DOP853 | 10⁻⁵ | 1.5·10⁻⁷, 9·10⁻⁷ |
| a coil of 10 g, a 5 cm disc in water (Q ≈ 7) | DOP853 | 10⁻³ | 1.8·10⁻⁴ |
| the support's power | the dampers' power in the steady state | 10⁻⁶, 10⁻⁵ | 6·10⁻⁸, 8·10⁻⁷ |
| the thread's quadrature (48 Gauss nodes) | adaptive quadrature | 10⁻⁶ | — |

## 6. Stated idealisations and their computed sizes

- The bob turns with its thread (STATED): a point-attached bob is a double pendulum; the slow mode's period differs by
  about 0.08 (r/l)³: 1.6·10⁻⁷ (25.4 mm at 1 m), 2.0·10⁻⁵ (25.4 mm at 0.2 m), 1.25·10⁻⁴ (60 mm at 0.25 m)
  (`double_pendulum_correction`).
- The added mass C_A = ½ (STATED): Stokes's small-amplitude value at a 2 s period is 1.05 for a 25.4 mm bob in air (βa
  4.1): the period's buoyancy-and-added-mass correction would be 157 ppm instead of 115 (steel) and 1764 instead of
  1292 (wood). The swing's amplitude (KC = 2πX/D ≈ 43 at 10°, 1 m) is far from Stokes's small-amplitude limit: a band.
- No history force (STATED, [weakens]): Basset's creeping-flow kernel along a 10° swing of the steel bob would do 25 %
  of the bob's drag work (13 % of bob + thread), its bound 2.5× (1.3×); kernels at finite Re lie below Basset's, so the
  true history force is smaller, but no established law bounds it tighter at Re ≈ 900.
- The disc's drag (STATED, [weakens]): at the amplitudes that keep the coils open, the 10 cm air disc works entirely
  below Re 10⁴ (share 1.000 at X = 82 mm) and the 5 cm water disc at KC 2–5: a steady C_D = 1.17 is a model there.
- [error in earlier] The design's §2.2 way 10 and Explore "Resonance" (352 07 + 100 g, a 10 cm disc in air, drives of
  2/5/10 mm: peaks 206/327/462 mm) are not reachable: every coil stays open only while the end's amplitude is below
  (W' − F₀)/k = 98 mm (F₀ = 0; 78 mm with F₀ = 0.20 N); the engine refuses those runs (`oscillator.coils_closed`). In
  air the drive must stay below 0.45 mm (F₀ = 0); the 5 cm disc in water keeps every coil open up to 50 mm of drive
  (peaks 17/27/39 mm at 2/5/10 mm, Q_eff 7.0/4.4/3.1; the resonance shifted to 1.33 Hz by the disc's added mass, 41.6 g).

## 7. Added by review R-S12's processing (AB4 step PA3, 2026-12-20)

- **Flat plates in oscillating flow — CHECKED** (`drag_cylinder.KC_PLATES_1958`, `plate_drag_ratio`): G. H. Keulegan &
  L. H. Carpenter, «Forces on cylinders and plates in an oscillating fluid», J. Res. Natl. Bur. Stand. 60, 423–440
  (1958), NIST's scan `nvlpubs.nist.gov/nistpubs/jres/60/jresv60n5p423_A1b.pdf` (sha256 201557cd94203f63; its text layer
  OCR). Table 4 «Plates» (p. 432) read on the page image at 300 dpi: 36 runs (42–77), C_m, C_d, U_mT/D, U_mD/ν (the last in
  units of 10², as printed); Table 2: plates 0.5–3 in wide, T = 2.075 s. Quoted: the abstract «For the plates the higher
  values of the drag coefficient are associated with the smaller values of UmT/D»; pp. 432–433 «The coefficient of
  drag, starting with an unusually large value, 10, decreases rapidly at first and then gradually for increasing period
  parameter. The final value is almost identical with that found for steady flow.» The plates' steady value is taken as
  their runs 73 and 74 (1.81 and 2.03 at U_mT/D 118.2 and 104.0). Their frequency parameter D²/(νT) = (U_mD/ν)/(U_mT/D)
  is about 2–3·10³, near a school bench's discs (water, 5 cm, 1.3 Hz: 3·10³; air, 10 cm, 1.5 Hz: 10³). Used only as a band
  for a disc's drag in oscillating flow (a proxy: 2-D plates, not discs), never as a disc's law.
- **Discs in oscillating flow — searched, not found at this frequency parameter.** Read: K. Thiagarajan & J. Moreno,
  «Wave Induced Effects on the Hydrodynamic Coefficients of an Oscillating Heave Plate in Offshore Wind Turbines», J. Mar.
  Sci. Eng. 8, 622 (2020) (MDPI, sha256 f0d560ba5378912a): «A circular heave plate of diameter 0.25 m and thickness 4.3 mm
  attached to a column of diameter 0.088 m», «over a range of KC values from 0.05–1.2 at a frequency of 1 Hz (β =
  62251)»; M. Ezoji, N. Shabakhty & L. Tao, «Hydrodynamic damping of solid and perforated heave plates oscillating at low
  KC number based on experimental data: a review», Ocean Eng. (2022), the author's version in Strathprints 80308
  (sha256 34b79c2cd7050e87), p. 9, on the fits C_d = A·KC^n of heave plates: «It has to be noted that these equations
  lack generality and cannot be applied to other experimental results.» No measurement of an isolated disc at D²/(νT)
  ~ 10³ and KC 0.3–5 was found open; the disc's steady C_D stays a stated model, with the plates' band.
- **The coil's rate — CHECKED** (`oscillators.helical_coil`): S. Ilijić, A. Babić, D. Ivrlač & A. DeBenedictis, «The
  nonlinearity of helical springs: An energy-based approach», arXiv:2510.16960v1 (2025) (sha256 e2bbbad7ad39d3df), eq.
  (34): k_fixed = G d⁴ π³ N₀² (1 + νχ₀²)/(8 L³ (1 − χ₀²)), L the wire's length, so k = G d⁴/(8 D³ N) for a closely
  coiled spring (χ₀ = 0, L = π D N); «k_fixed with χ0 = 0 is in accord with Sommerfeld's equation (43.7), p. 311, (see
  footnote after our Eq. (18)) and with other classical texts»; their steel springs measured «G = (82 ± 3) GPa», «consistent
  with realistic values for spring steel, G ∼ 80 GPa»: `STEEL_SHEAR_MODULUS` = 80 GPa. The thin-wire approximation
  (their assumption 3) holds for a school spring's index D/d ≈ 15–40.
- **Open coils, the static profile, a quadratic damper's loss** (`Spring.wound`, `oscillator.spring_slack`,
  `SpringOscillator.static_profile`, `Spring.self_stretch`, `quadratic_damping_loss`): closed forms of the model of §5
  (the tension F(s) = W' + m_s g (1 − s); the work (8/3) c X³ ω² of F = −c|v|v over a period of harmonic motion), tested
  against quadrature; an open coil hung by its ends cannot push, so a tension falling to zero is refused
  (`oscillator.spring_slack`), as a close-wound coil's falling to its initial tension (`oscillator.coils_closed`).
