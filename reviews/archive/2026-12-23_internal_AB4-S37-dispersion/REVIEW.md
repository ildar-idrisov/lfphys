# Internal review: S37 `s37_dispersion` «Dispersion: the prism, the spectrum, colour and the rainbow» (AB4-b, W37)

**Status: awaiting processing.**

* **Reviewer:** an internal agent (Claude), not the builder; 2026-12-23.
* **Under review:** the world as built in W37's snapshot (repository at adb7f43 plus the world): everything new or
  changed against adb7f43 — `visualizations/s37_dispersion/` (engine/prism_bench.py, colour_bench.py, rainbow_bench.py,
  worlds.py, viz.py, web/view.js, locales/ru.json, README EN/RU, tests incl. s37_screens.mjs),
  `docs/images/s37_dispersion.jpg`, and the S37 lines of planned.json, news.json, posters.json, test_site_registry.py,
  test_checkpoint.py, test_restore.py, test_i18n.py, pages.yml and the regenerated root READMEs. The files and their
  sha256: `reviewed_files.sha256`. The AB4-b engine (posed surfaces, `trace_scene`, `rays.prism`, gratings,
  `core.data_optics`) is not re-reviewed (archived reviews of 2026-12-22).
* **Method:** the world's claims reproduced by my own scripts (`scripts/`, outputs in `out/`), independent where a
  closed form or a second method exists: a 2D ray tracer of my own in the table's plane (Sellmeier from the makers'
  coefficients, vector Snell and Fresnel, the prism as a triangle turned about its centroid, the thick lens, the
  screen), IAPWS R9-97 implemented from the release (its Table 3 reproduced: 1.334344), Descartes in closed form and by
  a 2D trace, a concentric-shell tracer for the flask, the CIE 1931 colour-matching functions as the CIE tabulates them
  (not the engine's fit), a diffraction line-spread function of the iris; probes of the world's own code; mutants on a
  copy. All runs CPU-only in the `lfphys-viz` image (2 CPUs, 4 GB, cpuset 4–7); the snapshot was mounted read-only.
  Downloads (kept outside the repository): IAPWS R9-97 (sha256 ef7c8107d200f250…), the CIE's
  `CIE_xyz_1931_2deg.csv` (fa663e3535a7e076…); the FRP/AP 2/AQA quotations were checked in the design's own downloads
  (sha256 prefixes as `sources_checked.txt`), text extracted by me with pdftotext. No e-mail or personal identifier was
  sent in any request.

Severity: **error** (a wrong statement of physics or a wrong number shown to the user), **should-fix**, **nit**.
Counts: 3 errors, 10 should-fix, 13 nits.

## Scripts and outputs

| script | what | output |
|---|---|---|
| `scripts/indep_prism.py` | own 2D tracer: README §1 «Prism» table, h–r and F–C, lit ranges, Lab part 1 ways 1–3, the parabola, the goniometer, two prisms, the slit's focus, the magnification, the Watch's group delay | `out/indep_prism.txt` |
| `scripts/indep_slit.py` | Lab part 2: the pairs' distances, R = B·dn/dλ, the dip by the world's definition — geometric, in the world's 0.05 mm bins, with the iris's diffraction; Na D2:D1 1:1 and 2:1 | `out/indep_slit.txt` |
| `scripts/indep_rainbow.py` | IAPWS R9-97, Descartes (closed and traced), the flask's two bows and their shares, the wall's sensitivity, air's index | `out/indep_rainbow.txt` |
| `scripts/indep_colour.py` | the CIE's tabulated CMFs on the engine's data: the brightness table, the white paper's chromaticity, the filters against SCHOTT's printed illuminant-A values | `out/indep_colour.txt` |
| `scripts/probe_engine.py` | probes of the world's code: N-SF66's g line at 75–85°, the slit's place, the Watch's arrival map, the «light» weighting, white light at total-reflection edges (1 nm traces), the magnification, the «recombine» screen's colours, the interpolated place against direct traces | `out/probe_engine.txt` (1–6), `out/probe7.txt`, `out/probe8.txt` |
| `scripts/mutants.py` | 29 mutants on a copy (code: fast tests; README: with the private build) | `out/mutants.txt` |

`indep_prism.py`, `indep_slit.py` and `indep_rainbow.py` need only numpy (`python3 <script> --out …`); the others run
in the `lfphys-viz` image with the repository's PYTHONPATH (`--help` on each).

## Errors

### E1 — N-SF66's blue line (435.8 nm) is not totally reflected: it leaves the prism above 79° and misses the screen

`README.md:61–62` (and `README.ru.md:60–61`): «N-SF66's violet and blue light never leaves the prism toward the screen at
any angle of the table: it is totally reflected at the second face (n sin 30° ≥ 1 at 404.7 and 435.8 nm)»;
`README.md:118` «N-SF66, whose violet and blue never leave the prism»; `viz.py:150` (Lab part 1's goal, shown to the
student, EN and `locales/ru.json`) «N-SF66, whose violet and blue light never leaves the prism».

Evidence: n(435.83 nm) of N-SF66 = 1.98285 (SCHOTT's Sellmeier, my evaluation; the engine's the same), so
n sin 30° = 0.991 < 1. A 60° prism passes a ray at some incidence iff n < 1/sin(A/2) = 2; for 435.8 nm the second face
transmits when A − r₁ < asin(1/n) = 30.29°, i.e. r₁ > 29.71°, sin i > n sin 29.71° = 0.983, i > 79.3°. My tracer
(`out/indep_prism.txt`, «N-SF66's g line») and the probe of the world's own `prism_bench.chief` (`out/probe_engine.txt`
§1): at 75° and 79° «trapped»; at 80°, 82°,
85° the g line **leaves** the prism (20–28 % transmitted), turned by 105.0–106.4°, and **misses the screen** (fate
«missed»; the d line at the minimum is turned 88.1°, the screen spans ±300 mm at 1 m). Only the h line (n_h = 2.00921)
is trapped at every angle. The readout's own note at those positions says «misses the screen», contradicting the
README and the lab text. What the README asserts as way 4 («the violet and blue lines never reach the screen») is true;
its reason for the blue line is wrong, and «never leaves the prism» is false.

Fix: «N-SF66's violet line (n_h 2.009 ≥ 2) never leaves the prism at any angle (totally reflected at the second face);
its blue line (n_g 1.983) leaves it only at grazing incidence (from about 80°), turned by about 106°, and passes
beside the screen» (EN and RU, README §1 and §1 Lab work, `viz.py` STEPS goal and its RU). Add a test: N-SF66's 435.8 nm
chief ray «missed» at 85° and «trapped» at 75°.

### E2 — «The parabola through δ(i) puts its vertex at the minimum» is false for the fit the bench offers

`README.md:122` («a plot of δ against i with a parabola (its vertex the incidence of the minimum)»), `README.md:136–137`
(way 1: «The parabola through δ(i) puts its vertex at the minimum»), RU `README.ru.md:119`, `:132–133`; the bench:
`viz.py:166` (`"plot": {"x": "i", "y": "d546", "fit": "quadratic"}` over the recorded rows; the procedure says «turn
the table degree by degree»).

Evidence (`out/indep_prism.txt`, «parabola»): δ(i) is strongly asymmetric (steep toward the total-reflection edge,
flat toward grazing). A quadratic fitted to the green line's δ over the whole lab run puts its vertex at 50.35°
(fused silica; exact minimum 46.89°), 53.02° (N-BK7; 49.41°), 57.71° (N-F2; 54.30°), 66.85° (N-SF11; 63.63°): **3.2–3.6°
beyond the minimum**, and its value at the vertex differs from δ_min by −0.002 to +0.11°. Fitted only within ±5° of
the smallest reading the vertex falls 0.09–0.29° from the minimum. No test asserts the claim.

Fix: state the outcome as a way of the bench (it is a good one): «a parabola fitted to every reading of the turn
puts its vertex 3.2–3.6° beyond the minimum (δ(i) is not symmetric); fitted to the readings within about ±5° of the
smallest it finds the minimum within 0.3°» — numbers from the built lab.minimum atlas, asserted by a built test.

### E3 — «recombine»: the screen shows a short saturated spectrum, not «white light with coloured edges»

`viz.py:297–299` (the caption at 21 s), `README.md:38–40` («the spectrum on the screen shrinks from 63.2 to 4.8 mm, white
light with coloured edges»), RU `README.ru.md:37–38`, `locales/ru.json:50`.
With the preset's 0.5 mm slit (image 0.56 mm wide) and the colours displaced by 4.8 mm (404.7–656.3 nm; 480–656 nm over
2.3 mm, my tracer), each point of the screen gets only a narrow band of wavelengths. The world's own spectrum of the
preset (`out/probe7.txt`, the run's XYZ per bin): from u = −0.97 to 1.92 mm the chromaticity runs x, y = (0.71, 0.29)
red → (0.56, 0.44) → (0.43, 0.56) yellow-green → (0.18, 0.77) green → (0.04, 0.54) cyan → (0.11, 0.11) blue; nowhere
near the lamp's white (0.448, 0.408). The run computes a spectrum 13 times shorter, saturated throughout; the caption
and the README describe a recombination to white that the bench does not produce. (Newton's recombination to white
needs the image of the aperture wider than the colours' displacement.)
Fix: describe what the run shows («the spectrum shrinks to 4.8 mm: the colours leave the second prism parallel to
each other, displaced sideways»), or change the recording's set-up so it does recombine (a slit of about 5 mm, or the
second prism much closer), with the number from the run; add a test on the recording's colours.

## Should-fix

### S1 — The Watch caption's «16.2 ps» is the chief rays', not what the screen shows (13.1 ps)

`viz.py:248` (`WATCH["lag_ps"] = 16.2`), the caption `viz.py:286–288`, `README.md:35–36`, RU.
The Watch draws each bin «lit from the moment the run says its first light arrives» (`view.js` header; the arrival
map `arr` = the earliest group path per bin). The probe of the world's own spectrum (`out/probe_engine.txt` §3): the
arrival map gives the violet's place 13.16 ps after the red's (13.09 ps by the earliest within ±0.35 mm); 16.20 ps is
the difference of the two **chief rays'** group paths (my tracer: 16.20 ps chief, 13.49 ps earliest ray in the table's
plane — the rays nearest the apex have the least glass). The caption names what the student sees arrive, so it should
quote the arrival map's 13.1 ps (or say «along the central ray»). `WATCH["lag_ps"]` and `WATCH["spread2"]` are not
checked by any test (mutants C15, C16 survive): `test_the_watch_captions_are_the_runs` checks only `dev_d` and `spread`.
Fix: compute the lag from the run's arrival map in the test and assert both remaining captions' numbers.

### S2 — The slit's distance: «≈ 1004–1008 mm before the lens» is 942–950 mm

`README.md:172–173`, RU `README.ru.md:166`. The world's own `z_slit` (probe §2): −1002.3 (fused silica) … −1009.7 mm
(N-SF66), the lens's middle at z = −60: the slit stands **942.3–949.7 mm before the lens** (my tracer's focus
agrees: 943.3, 945.1, 947.7, 949.7 mm for N-BK7, N-F2, N-SF11, N-SF66). The README's figures are |z| (from the first
prism face) and even so a narrower range than the run's 1002–1010. The world's own check note (`worlds.py:331–334`)
prints the right distance. Fix the README (EN, RU).

### S3 — The sodium doublet's powers 1:1 are one end of a band; at 2:1 the Lab table changes

`prism_bench.py:88–91` (`CLASS_POWER`), `README.md:186–189`, §5 row 1; the slit table `README.md:150–158`.
The classes make D2 (588.995) and D1 (589.592) equally strong. For an optically thin sodium source the ratio is the
statistical weights' 2:1 (a law, not a lamp's property); self-absorption in a real lamp lowers it toward 1:1. So the
equal powers are the band's end, stated without the band. With the world's own dip definition
(`worlds.py:211–232`) my model (`out/indep_slit.txt`, rows «bin 2:1» and «diff 2:1») turns N-SF66 at 0.4 mm
(the world 13.3 %) into one line (0 %, in the world's bins as with the iris's diffraction), and N-SF11 at 0.15 mm (the
world 19.4 %) into 14.6 % in the world's bins and one line (0 %) with the diffraction (S4). The Hg yellow pair (both
«medium») is drawn equal as well; its real ratio is the lamp's. Fix: state the band (D2:D1 from 1:1 to 2:1) and either compute Na at 2:1 too or give the
widest resolving slit as a band; the Lab text's «the Na doublet only through N-SF11 (≤ 0.15 mm) and N-SF66
(≤ 0.4 mm)» then becomes «≤ 0.1–0.15 mm» and «≤ 0.3–0.4 mm».

### S4 — The prism bench is ray optics without saying so; the small-slit dips are set by the 0.05 mm bin

`README.md:§3` and §5 (no «diffraction»); `worlds.py:244–261` (the drawer's approximations); the slit table.
The iris (12 mm) diffracts: its line-spread function on the screen 1.08 m away has FWHM 0.052 mm at 578 nm
(`out/indep_slit.txt`), as wide as the screen's bin (0.05 mm) and comparable with the narrowest slit images (0.11 mm)
and the Hg pair's distance through N-BK7 (0.142 mm). My geometric model reproduces the world's dips only after the
world's own 0.05 mm cloud-in-cell binning is applied (N-BK7 Hg 0.1 mm: geometric 68.5 %, binned 22.4 % — the world
20.9 %; N-SF11 Na 0.1/0.15 mm: 79.6/52.0 → binned 47.3/21.5 — the world 52.2/19.4); the iris's diffraction gives
28.3 % and 52.9/22.5 %. So the small-slit cells are set by the bin, which happens to blur about as much as the
omitted diffraction. The resolving power R = B·|dn/dλ| (B the glass-path difference of the beam's edges) is 763 for
N-BK7 at the Na doublet (needs 987): N-BK7's sodium row (0 at every slit) is right for a physical reason the README
does not give. Fix: add to §5 and the drawer «ray optics: the iris's diffraction (about 0.05 mm on the screen) not computed; the
light meter reads 0.05 mm bins», and to Lab part 2's text that the narrowest slits are near the diffraction limit
(R = B dn/dλ per glass, a useful closed-form reference for the README).

### S5 — «Light on the screen» weights each wavelength by V(λ) only, not by the light's spectrum

`worlds.py:200–209` (`_luminous_share`), the README §1 table's column «light on the screen».
A luminous share of the light needs each wavelength weighted by the light's radiance × V(λ) (white light: the 2856 K
lamp; line lamps: the lines' assumed radiances); the code weights the traced wavelengths (or lines) by V(λ) alone, as if
the lamp were equal-energy and every Hg line equally strong. Probe §4: N-SF66, lamp 43.95 % (world) against 45.88 %
weighted by the light; N-SF66, Hg 45.95 % against 44.57 %; N-SF11, lamp 66.07 % against 66.46 %; N-BK7 unchanged to
0.04 %. The README's «44.0 %» and «66.1 %» become 45.9 % and 66.5 %. Fix the weighting (`lamp_radiance(lam)` or the
line's `L`), rebuild, update the README; a fast test of `_luminous_share` on a two-wavelength toy would catch it
(mutant C3, which drops the ghosts from this readout, also survives the fast tests).

### S6 — Explore «Prism»: the screen strip is re-windowed and re-scaled at every position, so the spectrum does not move on it

`web/view.js:192–199` (the window: the lit part with a 15 % margin, at least 20 mm, recomputed per shot); `README.md:44–46`
(«turn the prism and watch the spectrum move on the screen, stop and come back (the minimum deviation)»).
On the screen strip the spectrum always fills 1/1.15 of the strip, centred: it neither moves nor visibly changes its
length as the table turns; only the scale's numbers change (and the small bench drawing above). The README's main
promise of the screen is therefore not what the strip shows. The builder's notes call it a decision («re-windowed per
position»), but the README was not changed. Fix: one window per point, the union of the lit parts over all its
positions (fixed in the room, as the screen is), with the current position's spectrum moving and growing inside it; a
zoomed inset may keep the line structure visible. Or change the README to say the strip follows the spectrum.

### S7 — Cross-level links lost on the front page and the site: u44 ↔ s37 and s36 ↔ s37

Root `README.md` / `README.ru.md` regenerated (diff against adb7f43): u44's row loses «Same topic at other levels:
S37 · … (School, planned)» and s36's row loses its S37 entry; neither gains a link to `s37_dispersion`; s37's own row
lists only the planned S34 and S38 (school, the same level) and not u44 (the rainbow at university level, the
natural cross-level partner) or s36. The builder kept S37's related on the planned id to avoid re-recording s36/u44
(final.md (w8), design §9 Q7), but the visible effect is that a built world removed existing links (rule 15: «registered
everywhere automatically»). Fix: at least add `"u44_mie_scattering"` (and `"s36_lenses"`) to S37's `VIZ["related"]`
(S37 is not yet recorded publicly); the reciprocal entries at the next re-recording of s36/u44, or let the generator
resolve a planned id to its built world.

### S8 — Test gaps (mutants)

`scripts/mutants.py`, `out/mutants.txt`: **2 of 29 killed** — code 1 of 18 (only C7, the screen's illuminance doubled, by the ledger test), README 1 of 11 (only R9, part 1's range). Code mutants ran the fast tests only: any code change makes
the private build stale, so the built tests fail for that reason alone; in CI the atlases would be rebuilt, and the
built tests that compare README numbers would then probably catch some of the code survivors (C2 the dip window by the
slit table, C3 perhaps by the «light» column, C13 by part 1's ranges; not run), but not those whose output no test or README number pins: CLASS_POWER (C1), the
interpolation grid and blend (C4, C5), the white light's ghosts (C6), the Sun's disc (C8), the sky's solid angle (C9),
sunlight's temperature (C10, only orders are tested), the brightness reference (C11), the goniometer's «yellow» reading
the other line of the pair (C12: the test's reference follows the same constant), the interpolation check's tolerance (C14), the Watch captions (C15, C16), the Na rainbow weights (C17), the vertical magnification (C18).
README mutants: the built tests check the README's prism table only through δ(d), δ546, δ656, «light», the lit range and δ405, the slit table, the colours' red/green/blue rows and the rainbow rows, so these survive: the spectrum column (R1, and its RU twin R11), the white paper's row (R2), its chromaticity (R3), the blue filter's 0.66 % (R4), the wall's sensitivity 0.729° (R5), the glass bow's 5.10 % (R6), way 1's «3.4·10⁻⁵» (R7: the test asserts < 3.5·10⁻⁵ but not the printed figure), way 3's «1.23–4.20°» (R8), the incidence column (R10). Fix (cheap, fast tests): the Watch's lag and spread2 against runs (S1); the
colours' brightness table against `CB.seen` (both lights, white row included) and the white paper's chromaticity;
the flask's shares and the wall sensitivities and air's shift against `RB.sky_edges`; a sky's total against the
launched power (solid angle); the spectrum column of the README table against the chief rays.

### S9 — Lab part 1's turn was cut to the «lit» range for a test harness

`worlds.py:107–109`, `_lit` (`worlds.py:126–147`), `viz.py:153` (`"turn_range": "lit"`); builder's final.md (w6):
«`demo_screens.mjs` measures at the first position; on the Explore atlas the first, 25°, is total reflection».
The lab's table now starts where every line already reaches the screen (fused silica 27°, …, N-SF11 58°), so the
bench no longer shows the lines vanishing one after another at the total-reflection edge (violet first) — a real
outcome and a wrong way (reading «all lines» at an angle where one is missing). The README states the range (nothing
is hidden in the text), but the reason for the cut is a test's convenience, not the bench. Suggestion: keep the full
25–85° turn (null readouts with their notes «totally reflected inside the prism» / «misses the screen» are already
honest) and make the harness measure at a lit position, or keep «lit» and say in the README why (the table's own
range); either way record the decision.

### S10 — The white light's interpolation is not honest near a total-reflection edge (0.3–3.2 mm off)

`prism_bench.py:463–506` (the place: `materials.Pchip` through the 10 nm nodes' centroids), the world's check
`interp` (`worlds.py:314–329`, 585 nm at the d minimum only), the test (`test_s37_dispersion.py:143–153`, N-SF11 at
its minimum only), `README.md` §3, §4 («within half a bin»), §5 row 4 («checked»).
Near the edge where the second face starts to reflect totally, the exit turns toward grazing and δ(λ) steepens
without bound, and at the first lit node only part of the beam passes; a monotone cubic through 10 nm nodes cannot
follow that. Direct traces against the world's interpolated place (`out/probe8.txt`; half a bin is 0.025 mm):
N-SF66 at its d minimum (edge ≈ 469 nm): 475 nm −3.22 mm, 485 nm +0.28 mm, 505 nm −0.017 mm; N-SF11 at 52° (edge ≈ 529
nm): 535 nm +2.61 mm, 545 nm −0.13 mm, 575 nm +0.078 mm; N-BK7 at 30° (edge ≈ 420 nm): 425 nm +0.30 mm, 435 nm +0.61 mm —
up to 130 bins. The flux and the edge's wavelength are right (traced every 1 nm: the edge within 1 nm of the drawn one,
the luminous flux within 0.1 %, `out/probe_engine.txt` §5); the place and shape of the light within about 15–30 nm of
the edge are not. It concerns every Explore «Prism» point near the edge and N-SF66 at its minimum (a README table
position). Fix: refine the wavelength grid where it is needed (trace extra wavelengths between two nodes whose
centroids differ by more than a few bins, or whose powers differ by more than a set fraction, recursively), and make
the check `interp` test the worst interval (the largest centroid step) of each point rather than 585 nm; state the
remaining error.

## Nits

* **N1** `README.md:169`, `prism_bench.py:14`: «the slit (0.2–2 mm wide…)»; Lab part 2 uses 0.1–2 mm, the schema
  0.05–5 mm.
* **N2** `README.md:37–38`, `prism_bench.py:23–24`, `GAP2` comment: «the second … 100 mm further along the d ray». The
  100 mm places the second prism's far face's middle on the undeviated continuation of the d ray; the air gap the d ray
  actually crosses between the prisms is 63.1 mm (my tracer: exit (22.8, −10.2) → entry (64.9, −57.2) mm).
* **N3** `README.md:136`: «the goniometer's 0.05° alone is ±4·10⁻⁴ in n»: dn/dδ = cos((A+δ)/2)/(2 sin(A/2)) gives
  6.0, 5.7, 5.1, 3.9, 2.4·10⁻⁴ per 0.05° for the five glasses: say «2.4–6.0·10⁻⁴».
* **N4** `README.md:139` way 2: «the violet's own minimum lies 0.7–3° further»: the grid's values; the exact minima are
  0.51° (N-BK7), 1.33° (N-F2), 3.47° (N-SF11) beyond the green's.
* **N5** `locales/ru.json`: «Primary bow at 550 nm: light reflected at the glass's outer surface» → «Первичная, 550 нм:
  отражение от стекла снаружи» reads as a reflection from outside; it is the reflection inside the glass at its outer
  surface: «…: отражение на внешней поверхности стекла (изнутри)». The readouts «Первичная, 400 нм» lack a noun
  («Первичная дуга, 400 нм», if it fits at 390 px).
* **N6** `worlds.py:434–438`, `colour_bench.schott_A`: the check's 0.005 is used up by the engine's CMF fit: with the
  CIE's tabulated functions the four filters agree with SCHOTT's printed illuminant-A x, y within 0.0004
  (`out/indep_colour.txt`), with the fit RG610 is 0.0038 / 0.0035 off — the check cannot see a data error of 0.004.
  The README's brightness digits carry the fit's error too (blue filter 0.65 / 0.66 % vs 0.67 / 0.68 % with the CIE's
  table; in sunlight 1.56 / 1.61 % vs 1.62 / 1.66 %; white paper x 0.4483 vs 0.4492): fine as stated in §5 row 6, but
  two decimals overstate it.
* **N7** README §5: the slit image's curvature along its height is not mentioned (final.md item 7 has it); «the
  glasses' indices relative to air» is not certain for fused silica (the engine's dataset: Malitson's air/vacuum
  convention not checked, about 3·10⁻⁴ in n, ≈ 0.03° in δ_min).
* **N8** `rainbow_bench.py:10–11`: «air's own … would lower every bow»; the bow's radius grows (+0.054°, the README).
* **N9** Explore «Prism» opens at 25°, where every glass reflects everything totally (final.md item 5: «a world cannot
  choose an axis screen's opening position»). A better fix than none: a framework key for an axis screen's opening
  position (e.g. `axis.start: <value>` or «the position whose measurable is smallest»), in RULES' explore-screen keys and
  the player; or for
  this world start the turn at each glass's last trapped angle (one dark position kept, the vanishing still visible).
* **N10** `test_i18n.py`/`test_restore.py` SMALL `{"mode": "slit", "light": "na"}`: safe for other worlds (keyed by the
  id), but every preset of S37 then runs in slit mode, so the turn and flash modes (the Explore and Watch defaults) and
  their notes («totally reflected inside the prism», «misses the screen», «part of it does not reach the screen») are
  never run by the dynamic i18n and restore tests (their msgids are only checked statically).
* **N11** Layers: `rainbow_bench.Wall` (BOROFLOAT 33's curve shifted to DURAN's n_d) and `Water` (with a numeric dn/dλ)
  define materials in the world; a DURAN-band material belongs next to `core.data.DURAN_ND` in the engine's data.
* **N12** `viz.py:205–206`: the FRP 11 lab «Наблюдение дисперсии света» is attached to part 2 (the slit's width and the
  yellow pair, a resolution exercise); part 1 (n(λ) by the minimum) observes the dispersion itself.

* **N13** Phone layout of «Rainbow» is marginal: my first `demo_screens.mjs` run (EN, 390×844) failed «each control on
  the screen together with the view» for `rlight_c` (control at 815–892 px of 844); a rerun at 390×844 passed (the
  Light control ends at about 826 px). A few pixels of wrapped text decide it; shorten the options' labels or the
  readouts' labels at this width (`out/browser/`).

## Confirmed (useful)

* The prism (`out/indep_prism.txt`): n_d, i_min, δ(d) 33.644 / 38.647 / 48.197 / 66.343 / 88.070°; δ at 404.7 / 546.1 /
  656.3 nm and the h–r (1.218 / 1.537 / 3.873 / 10.249°) and F–C (… 11.639°) spreads to the printed digits; the spectrum
  404.7–656.3 nm on the screen 19.59 / 24.75 / 63.20 / 170.13 mm (README 19.6 / 24.8 / 63.2 / 170.1); N-SF66's h
  trapped; the green line's lit ranges 26–81 / 30–82 / 38–83 / 52–85 / 69–85° and Lab part 1's 27–81 / 31–82 / 40–83 /
  58–84° exactly; way 1 within 3.4·10⁻⁵ (largest: N-SF11 green on the 1° grid), way 2 6.35·10⁻⁵ / 5.17·10⁻⁴ / 2.90·10⁻³,
  way 3 +0.0145 / +0.0143 / +0.0165 / +0.0207 / +0.0175 with 1.23–4.20°; two prisms 4.77 mm; the slit image's
  magnification 1.12–1.13 horizontal, 1.13–1.14 vertical; Fresnel transmission at the minimum consistent with the
  «light» column for fused silica (83.54 % chief ray, no absorption: 83.5 %).
* Lab part 2's pair distances 0.142 / 0.328 / 0.761 / 1.828 (Hg) and 0.038 / 0.087 / 0.200 / 0.469 mm (Na), and the dip
  table within a few % once the world's bins are applied (S4).
* White light at total-reflection edges, the flux: traced every 1 nm, the light reaches the screen from 420 (N-BK7 at
  30°), 469 (N-SF66 at its minimum), 529 nm (N-SF11 at 52°); the 10 nm nodes draw from 420, 470, 530 nm and the luminous
  flux differs by ≤ 0.1 % (`out/probe_engine.txt` §5); away from the edges the interpolated place agrees with direct
  traces within half a bin (505 nm in N-SF66: −0.017 mm). Its place near the edges does not (S10).
* The rainbow (`out/indep_rainbow.txt`): 40.567 / 41.834 / 42.440°, 1.873°, secondary 51.331°, Alexander's band 9.497°
  (closed form = trace to 10⁻⁴°); the flask's glass–air bow 42.946 / 42.960° and the water–glass bow 46.131°, shares
  5.10 % and 0.23 %, the wall's sensitivity 0.729° / 1.507° (1 / 2 mm), the 0.1 µm wall → the drop's bow; air's index
  +0.054°; the bench's air wavelength used as IAPWS's vacuum one moves the bow by +0.0008° only.
* The colours: the four filters' data and Bouguer–Lambert conversion at 2 mm against SCHOTT's printed illuminant-A
  chromaticity within 0.0004 with the CIE's tables; the brightness table reproduced to the fit's accuracy (N6).
* Curriculum quotations (FRP 7–9, FRP 10–11, AP 2, AQA): all nine found verbatim in the downloaded texts.
* Paths and licences: no temporary-folder or host paths in the world's files; SPDX lines in every .py/.js/.mjs; «the owner» not
  needed; no gendered pronouns; the shared tables' S37 entries affect only S37.

## Not checked

* SCHOTT's filter data sheets and NIST's line tables were not re-downloaded (engine data, reviewed with E-DATA); the
  world's use of them was checked (S3, N6).
* The full world was not rebuilt; README numbers were compared with the builder's private build through the world's
  own built tests and my independent scripts.
* Browser (my private server on another port, the builder's recordings, read-only): `demo_screens.mjs` for s37 in EN at
  1280×800 and 390×844: 559 checks passed, 1 failed (N13), and the 390×844 rerun «all passed»; `s37_screens.mjs` EN and
  RU at both sizes «all passed» (`out/browser/`). `demo_screens.mjs` in RU was not rerun (the builder's logs: all
  passed).
