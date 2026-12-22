# Optical data for the school optics benches, their sources and checks — 2026-12-21/22 (AB4-b step E-DATA)

Purpose: the record behind the data that AB4-b's design asks of step E-DATA (`explore_AB4_2026-12-19_design.md` §3.1
«Data», and what §3.2–3.4 need): soda-lime float glass (the plane mirror's glass), a borosilicate glass (the flask's
wall), SCHOTT colour filter glasses, a polariser sheet's principal transmittances, a colour chart's spectral
reflectances, lamp lines; and the school's diode laser (§3.4: «650 nm nominal: its sheet read in E-DATA»). Where the
data went, and why there:

| data | engine | why there (`../LAYERS.md` §1: numbers enter the core with their source) |
|---|---|---|
| soda-lime glass, BOROFLOAT 33 | `core.data` (`OPTICAL_MATERIALS`, `DATASETS` `soda_lime_rubin`, `schott_borofloat33`, `DURAN_ND`), served by `core.optics.materials` (two new forms, `power` and `table_n`) | optical media like the other glasses: `index`, `dindex`, `internal_transmittance`, `interfaces.stack` and the ray tracer take them unchanged |
| filter glasses, polariser sheet, colour chart, lamp lines, lasers | `core.data_optics` (new; core, data; `DATASETS` parts for the worlds' panels) | measured data with their own access (a filter's τᵢ at a thickness, a sheet's k₁, k₂, a patch's reflectance, a lamp's lines); not optical media of `materials` (a filter's index is printed to two or three decimals only, in a range narrower than its table); a module of its own, like `core.data_alloys`, keeps `core.data` (4 500 lines) from growing further |

Every file was downloaded into the step's notes folder (outside the repository), with a generic client name and no
e-mail or personal identifier in any request; numbers were compared by script, not by eye, except where a scan's text
layer is unreadable (said so). sha256 prefixes (16 hex digits) identify the files. Status codes as in
`materials_2026-11-18.md`: CHECKED / TRANSCRIPTION / DIFFERS. The scripts and their outputs: `optics_data_2026-12-21/`
(each with its SPDX lines and `--help`).

## 1. Licences

- **refractiveindex.info database** (`LICENSE` sha256 36ffd9dc085d529a, the same file as in 2026-11-18): CC0 1.0.
- **SCHOTT** (BOROFLOAT 33 page and brochure, DURAN brochure, filter glass data sheets, pocket catalogue) and **Knight
  Optical** (polariser sheet), **LD Didactic** (shop pages): product data; the engine records facts (printed constants
  and measured values, transcribed and cited; a curve digitised as numbers), not the documents (as for SCHOTT's and
  TDK's sheets before).
- **NIST** SRD 108 (Handbook) and SRD 78 (ASD). NIST's terms, read 2026-12-22 (generic client, pages kept in the
  processing's notes outside the repository):
  - «Public Law» (www.nist.gov/srd/public-law, sha256 of the page 16bc1bec1543b776): «Standard Reference Data (SRD)
    are copyrighted by the U.S. Secretary of Commerce on behalf of the United States of America. All rights reserved.
    None of our SRD may be reproduced, stored in a retrieval system or transmitted, in any form or by any means,
    electronic, mechanical, photocopying, recording or otherwise, without prior permission.» It quotes the Standard
    Reference Data Act (Public Law 90-396), Section 6: «...the Secretary may secure copyright and renewal thereof on
    behalf of the United States as author or proprietor in all or any part of any standard reference data which he
    prepares or makes available under this Act, and may authorize the reproduction and publication thereof by
    others.»
  - «Copyright, Fair Use, and Licensing Statements for SRD, Data, Software, and Technical Series Publications»
    (www.nist.gov/open/license, sha256 03d85320829309a4), section «Standard Reference Data (SRD)»: «The Standard
    Reference Data Act, 15 U.S.C. § 290e, empowers the Secretary of Commerce to secure copyright on behalf of the
    United States in Standard Reference Data (SRD) prepared by NIST. SRD data products should include the following
    statement: Copyright protection on this compilation of data has been secured by the Secretary of the U.S.
    Department of Commerce on behalf of the United States in the United States and all countries that are parties to
    the Universal Copyright Convention, pursuant to Section 290(e) of Title 15 of the United States Code. NIST
    Standard Reference Data (SRD); ©Copyright [©YEAR] by the U.S. Secretary of Commerce on behalf of the United States
    of America. All rights reserved. For SRD that is licensed, licensing information is available at
    http://www.nist.gov/srd/.» Its permissive terms («You may improve, modify, and create derivative works of the
    data …») are given under «Fair Use of Other NIST Data/Works», for «Data/works created by NIST employees that are
    not covered by the Standard Reference Data Act», not for SRD.
  - Neither page says how single values taken from an SRD compilation are treated; the Handbook's pages carry no
    notice of their own.
  - **What the engine keeps** (the response to review R-AB4b-DATA, S2, decided by the integrator under the owner's
    delegation, the conservative reading): only the facts the benches use — the air wavelengths of the lines of Hg,
    Na, He and H between 350 and 800 nm of a coarse class «strong» or «medium» of this project's own (§7), each
    wavelength cited to the Handbook (SRD 108) as its source, and the He-Ne line. Not reproduced: the Handbook's
    selection of lines as a whole, its intensity scale, its codes and its reference keys (the first version of this
    step had taken 158 rows with them: [error in earlier]); the ASD's wavelengths (the comparison file
    `lines_vs_asd.txt` keeps only the differences and pass/fail).
  - **For the owner** [neutral, open: STATUS]: asking NIST's SRD programme for permission would allow the full
    tables (intensities, codes, references; more lines and spectra); until then the reduced table stands. The older
    water data from SRD 69 (`core.data`, before this step) raises the same question and is not changed here. Not legal
    advice.
- **Colour chart.** BabelColor's averaged ColorChecker spectra (babelcolor.com): its «Legal information» (updated
  2025-01-01, sha256 94d3ddc1a8490609): a site that links «May link to but not replicate, without written consent,
  BabelColor content» — **not usable**. The CIE's data tables (test-colour samples, CMFs, illuminants;
  files.cie.co.at metadata «rightsIdentifier : CC BY-SA 4.0») — **copyleft, not in the repository** (used once, outside
  it, §4). Taken: Liu, Xiao, Pointer, Liu, Li, He, Xie, «Spectral reconstruction using iteratively reweighted-regulated
  model from two illumination camera responses», Zenodo record 5730472 (2021-11-26), licence `cc-by-4.0` (record
  metadata) — permissive with attribution. CC BY 4.0 §3(a) asks, when the material is shared, for the creators'
  identification, a notice that refers to the licence with its URI, a URI to the material and an indication of
  modification; §2(a)(5)(B) forbids imposing additional or different terms on it. So (review S3): the 24 rows are
  marked as third-party data under CC BY 4.0, not under the project's licences, in the repository's `NOTICE` and in
  `lfphys/NOTICE` (the dataset's title, its seven creators, the DOI, the licence's URI and «24 of its 140 rows …,
  values unchanged») and beside the table in `core.data_optics` (an SPDX snippet `SPDX-SnippetBegin` /
  `SPDX-License-Identifier: CC-BY-4.0` / `SPDX-SnippetEnd` with the same line); the module's basis names the licence's
  URI and the excerpt. (`LICENSE.md` §1.1 excludes the third-party components named in `NOTICE` from the Software.)

## 2. Window and laboratory glass

### 2.1 Soda-lime float glass: Rubin 1985 — CHECKED (formula, Table 2's n), TRANSCRIPTION CHECKED (κ)

Source: M. Rubin, «Optical constants and bulk optical properties of soda lime silica glasses for windows», LBL-13572
(preprint, June 1984; Solar Energy Materials 12, 275–288 (1985)), escholarship.org item 8vm0x7jd (scan, sha256
aaf2d166a3cdef8b). Quoted (p. 7, read on the rendered page): «Therefore, we can use n as determined for a "light crown"
glass of similar composition to window glasses [20]. A simplifed form of the dispersion equation proposed by Herzberger
[21] fits these data to the third decimal place over the entire solar spectrum: n = 1.5130 − 0.003169λ² +
0.003962/λ²» (eq. 7; λ in µm, as the table shows); p. 6: «For soda lime glasses of similar composition to window
glasses, the reported variation in n does not exceed 1% for any λ.» [20] is Cleek and Villa, J. Opt. Soc. Am. 49, 1090
(1959). κ: «Table 2. Absorption coefficients in the solar spectrum for window glasses», columns Clear, Bronze, Grey,
Green, Low-Iron, 0.31–4.6 µm (κ from the measured normal transmittance by eq. 9).

- eq. (7) in the engine as `power` terms ((1.5130, 0), (−0.003169, 2), (0.003962, −2)); n_d 1.52338 (587.5618 nm),
  1.52163 at 632.8 nm, 1.53668 at 404.7 nm.
- Table 2's n column is eq. (7) rounded to three decimals at every row the text layer reads (two rows, 0.74 and
  3.50 µm, fall on a rounding tie) (`rubin_check.txt`; test spot values).
- κ of the clear glass: the refractiveindex.info file `glass/misc/soda-lime/nk/Rubin-clear.yml` (sha256
  73139b7cc4ed0af9), 106 rows, against the scan's text layer: 98 rows equal by script, the 8 rows the OCR garbles
  (0.40, 0.47, 0.54, 0.60, 0.66, 0.80, 1.80, 4.50 µm) equal on reading the OCR line («2.04 7x1o- 7», «1.98Bx10-7» …).
- Band: Rubin's index is a light crown's; float glasses measured since (refractiveindex.info, CC0, not used as data):
  Vogt et al., IEEE J. Photovolt. 6, 111 (2016), 1.514 at 0.59 µm for 5, 10 and 703 ppm Fe₂O₃; Kamptner et al. 2024
  (a Marienfeld slide, the float glass's air side) 1.5224 at 0.58 µm — a band of about 0.01 for a particular pane
  (in `validity`). κ by glass type in the visible (Table 2 at 0.55 µm): clear 2.200·10⁻⁷, low-iron 4.63·10⁻⁸, bronze
  3.7·10⁻⁶, grey 4.9·10⁻⁶.
- For the mirror bench: 4 mm of clear glass passes 97.9 / 98.0 / 93.7 % at 450 / 550 / 650 nm (8 mm, a
  back-silvered mirror's double pass at normal incidence: 95.8 / 96.1 / 87.9 %) [useful: the mirror's green tint and a
  few per cent of the «87.6 %» of design §3.2, which took N-BK7 without absorption].

### 2.2 BOROFLOAT 33 and DURAN (SCHOTT) — CHECKED, one DIFFERS within SCHOTT's own data

Sources: SCHOTT, «Technical details» of BOROFLOAT (www.schott.com/en-us/products/borofloat/technical-details, read
2026-12-21, sha256 of the saved page e31848505a26d463): «Optical index of refraction — Wavelength λ (nm) / Refraction
index n: 435.8 1.48015; 479.9 1.47676 (nF’); 546.1 1.47311(ne); 589.3 1.47133; 643.8 1.46953 (nC’); 656.3 1.46916»,
«Reference values, not guaranteed values.», «Abbe number (ve = (ne – 1) / (nF‘ – nC‘)): 65.41», «Refraction index (nd
(λ587.6 nm)): 1.47140», «Dispersion (nF – nC): 71.4 x 10-4»; «BOROFLOAT® 33 – Optical Properties» (SCHOTT North
America, PDF of 2021-06-28, sha256 aa4bb1dd713e308e): «λ 248.3 296.7 365.0 435.8 480.0 546.1 587.6 632.8 643.8 852.1
1014.0 1529.6 / n 1.525 1.504 1.489 1.480 1.477 1.473 1.471 1.470 1.470 1.465 1.463 1.456», «* calculated value done
by extrapolation of the dispersion curve» (248.3 nm, left out), the luminous transmittance «V (380 –780 nm) % 92.8
92.7 92.6 92.5 92.5 … 92.0 91.9» for 0.7 … 11.0 mm, «* Floated glass surfaces show typically around 8 % reflection
losses.»; DURAN: «DURAN® Tubing, Rods and Capillaries made of Borosilicate Glass 3.3» (PDF of 2022-07-29, sha256
f8007db842b56e1e): «Index of refraction (l = 587.6 nm) nd 1.473», «Stress-optical constant (DIN 52 314) K 4.0 · 10 – 6
mm2 · N –1».

- The engine's `table_n`: the five-decimal values where printed, the three-decimal values outside 435.8–656.3 nm;
  each node's precision its own printed digit; PCHIP. Every printed index reproduced at its node; the brochure's
  three-decimal values at 435.8, 480.0, 546.1, 587.6, 632.8 and 643.8 nm reproduced by the interpolant to the third
  decimal; normal dispersion over the range; the interpolation within the module's estimate against Akima's
  interpolant (1.4·10⁻⁴ – 8·10⁻⁴: the three-decimal nodes dominate the leave-one-out estimate; the five-decimal nodes
  scatter by 2.6·10⁻⁵ about a three-term Cauchy curve).
- ν_e from the printed indices 65.44 against the printed 65.41 (the fifth decimal allows ±0.13): consistent.
- **DIFFERS** [neutral]: n_F − n_C from SCHOTT's own indices is 72.0·10⁻⁴ (C, F of TIE-29), the printed «71.4 x
  10-4» lies 0.6·10⁻⁴ below (the indices' rounding allows 0.2·10⁻⁴). The engine keeps the indices; the printed number
  is quoted in `validity`.
- Not used: a hidden, clipped text block in SCHOTT's 2019 one-pager (sha256 528ad7d3e42a592d) with the same indices;
  the refractiveindex.info files BOROFLOAT33.yml (Polyanskiy's own Sellmeier fit of the 2021 brochure, κ digitised
  from figures) and DURAN.yml, whose header prints «nd: 1.527» against its own table's «0.5876 1.473»
  [error in earlier — of that database, not of the engine].
- Absorption left out (κ = 0): V falls by 0.9 % from 0.7 to 11 mm, so a wall of up to 2 mm absorbs less than 0.2 % of
  visible light (stated).
- **The flask** (design §3.3, «a constant 1.473 here, *estimate*»): 1.473 is DURAN's printed n_d; DURAN prints no
  dispersion; BOROFLOAT 33, the same glass type 3.3 by the same maker, has n_d 1.47140 — 1.6·10⁻³ lower, more than
  DURAN's rounding. So the flask's wall is a band n_d 1.4714–1.4735 (DURAN_ND and BOROFLOAT 33 in the engine) [useful:
  the design's hypothesis that the flask's bow lies 1.1° from the drop's can now be computed by W37 with read data].

## 3. SCHOTT colour filter glasses — CHECKED

Sources: SCHOTT, «Optical Filter Glass Data Sheets», «Version June 2026» (media.schott.com content
914ce28285c148de9c3388aae9b343b5, `schott-optical-filter-datasheet-collection-en.pdf`, 169 pages, sha256
364ca8904400e334): one two-page sheet per glass — RG610 (p. 123, status 09.09.2021), GG495 (p. 111, 18.11.2020), VG9
(p. 57, 03.12.2020), BG25 (p. 11, 03.12.2020). SCHOTT's BG12 (the design's example) is not in the collection; BG25 (blue
bandpass, dominant wavelength 463 nm at 1 mm under D65) is taken for blue and GG495 for the design's «yellow». The
collection's introduction: «Note that the wavelength must be entered into the Sellmeier dispersion formula in units of
µm»; «The internal transmittance τi is given for the respective reference thickness d.» SCHOTT, «Optisches Filterglas»
pocket catalogue (German, PDF of 2025-11-24, `schott-filter-glass-pocket-catalog-de.pdf`, sha256 c23b360c07b3fd14),
§3.2–3.3: eq. 2 «P(λ) ≈ 2n(λ)/(n²(λ) + 1)» («Unter der Bedingung inkohärenter Strahlung, senkrechter Einstrahlung,
Berücksichtigung von Mehrfachreflexionen und der Vernachlässigung der Absorption»); eq. 6 «τ(λ) = P(λ) · τi(λ)»,
«Insbesondere die Näherungsgleichung 6 wird in unserem Katalog und unserem Kalkulationstool angewandt»; eq. 7
«τi, d1(λ) = (τi, d2(λ))^(d1/d2)» (Bouguer–Lambert, «für senkrechten Strahlungseinfall und unter der Annahme einer
homogenen Absorption»); «Schwankungen des Brechungsindex in der Größenordnung von ± 0,01 sind von Charge zu Charge
möglich». (English renderings in the module are this step's translation.)

- The collection carries no statement whether its wavelengths are in air or in vacuum (searched: the text of all its
  pages; the pocket catalogue speaks of the glass–air interface only for the reflection loss): the module says so
  (the difference, about 0.15 nm at 550 nm, lies far below the edges' ±6 nm). [error in earlier: the module's
  docstring had said «in air where the source says so (the filter glasses' …)»; review S6]
- The URL serves re-stamped issues: on 2026-12-21 the collection became «Version December 2026» (sha256
  d4da54e895261a9e, by the review), the four sheets' status dates and all values checked unchanged; the sha256 above
  identifies the copy read (review N3).
- Transcription: `parse_schott_filters.py` reads the collection's text layer (each sheet's P_d, d, indices,
  Sellmeier coefficients and range, guaranteed values, edges, colour table, and the «Internal transmittance τi at
  reference thickness» table, the decimal commas as points, «<» kept); `make_literals.py` writes the module's
  literals from it (to 1200 nm, 10 nm steps). **[error in earlier]** (review S1): RG610 and GG495 print their rows
  200–310 nm as «< 1,0E-05» (two digits) and from 320 nm as «< 1,000E-05»; the first parser read only four-digit
  mantissas and dropped those 12 rows, so the two longpass tables started at 320 nm and refused 200–310 nm. The parser
  now reads any mantissa length; the regenerated tables start at 200 nm like VG9's and BG25's (101 rows each), and
  every other literal regenerated identically (the review's `response_checks/regen_compare.py`).
- Checks (tests): every node reproduced; Bouguer–Lambert exact at the nodes; the guaranteed values (VG9 «τi (450 nm) ≤
  0,21», «τi (514 nm) ≥ 0,67», «(633 nm) ≤ 0,15», «(725 nm) ≤ 0,07», «(1060 nm) ≤ 0,18»; BG25 «(334 nm) ≤ 0,8», «(405
  nm) ≥ 0,93», «(488 nm) ≤ 0,39», «(725 nm) ≤ 0,36») hold; the longpass edges: RG610 «λi 0,5 = 610 nm ± 6 nm» — the
  interpolated τᵢ(3 mm) crosses 0.5 at 609.45 nm; «λs (τi,U = 1E-05) = 530 nm», «λp (τi,L = 0,94) = 690 nm» hold;
  GG495 «495 nm ± 6 nm» — 495.28 nm; 430 nm, 0.92 at 560 nm hold; P_d = 2n_d/(n_d² + 1) to the printed three decimals
  with n_d from the Sellmeier formula (the printed n_d of RG610 and GG495 has two decimals, 1.51, 1.52: their bands
  contain P_d); the Sellmeier coefficients reproduce every printed index in their range to its decimals; the colour
  coordinates under A (Planck at 2856 K, the engine's CMF fit) within 0.006 in x, y (largest 0.0039).
- Interpolation: ln τᵢ by PCHIP; the leave-one-out estimate (`filter_interpolation_error`) bounds Akima's interpolant
  at every interval's middle away from the detection limit. Near the edges the estimate is large (RG610 at 550 nm:
  Δln τ ≈ 1, where τᵢ ≈ 10⁻⁵) — stated.

## 4. A one-off check outside the repository: the filters' colours with the CIE's tables

The CIE's own tables (files.cie.co.at: `CIE_xyz_1931_2deg.csv` fa663e3535a7e076, `CIE_std_illum_D65.csv`
e76f210bffff3d55, `CIE_std_illum_A_1nm.csv` 61ef23fe146b8b66; CC BY-SA 4.0, so used only here, in a script kept in the
step's notes and not in the repository) with the engine's transcribed τ = P_d τᵢ^(d/d_ref), 380–780 nm at 1 nm, against
the sheets' printed x, y, Y at 1, 2, 3 mm under D65 and A, run 2026-12-22 in the `lfphys-viz` image: **every printed
x, y reproduced within 6·10⁻⁴ (24 of 24 cases, the printed rounding is 5·10⁻⁴), Y within 0.1** — the transcription,
P_d τᵢ and Bouguer–Lambert confirmed [useful]. With the engine's own means (the Wyman–Sloan–Shirley fit; for D65 the
CIE table, the engine having no D65) the largest difference is 0.0039 (RG610 under A), which sized the in-repository
test's 0.006.

## 5. The polariser sheet — digitised from the vector drawing, CHECKED for consistency

Source: Knight Optical, «POLARISERS — Title: Linear Sheet Polariser — Material/Specification: HN38 replacement -
Visible grade/ 38% transmission — Range/Description: POL-HN38-R» (knightoptical.com/wp-content/uploads/2020/02/
Polariser-Sheet-Visible-38T-Replacement-POL-HN38-R.pdf, PDF of 2012-11-21, sha256 b7fb97b71fd35bce): two charts
«Single and Parallel Transmission in Unpolarized Light» (0–50 %) and «Crossed in Unpolarized Light» (0–0.25 %),
400–750 nm, and «Single: Transmittance for single film / Parallel: Transmittance for double film, axis parallel /
Crossed: Transmittance for double film, axis crossed»; «Type: Neutral Grey Linear Polariser», «Substrate: Cellulose
Triacetate», «Transmission single pass: 38%», «Transmission double pass, parallel: 30%», «Transmission crossed:
0.033%», «Efficiency: 99.91%». Edmund Optics' XP38 and XP42-18 sheets (sha256 c200ed2f069bd3d9, f2170fc1a76c9a65) print
only single numbers («Single: 38.5 ±2 Parallel: 30.1 Crossed: <0.004»); Thorlabs' pages serve a script page to an
automated client (as in the design's Appendix B); no other maker's curves were found.

- Digitisation (`svguse.py`, `polariser_digitise.py`): the page converted by poppler's `pdftocairo -svg`; the curves
  are vector paths (green single, red crossed: polylines; the cyan dashed parallel: filled dashes, their centre lines);
  the axes mapped by the charts' own tick strokes; the charts are category charts whose vertices sit at the categories'
  centres, half a category right of the labelled tick: so λ = 400 + (x − x₄₀₀)/step − 0.5, and every vertex then lies
  within 0.049 nm of a whole nanometre (336 and 355 vertices, 400–760 nm). Tabulated at every nanometre (linear along
  the drawn polyline); the parallel curve's dashes end at 758.3 nm.
- Consistency (two sheets of the same film, unpolarised light: T_s = (k₁ + k₂)/2, T_p = (k₁² + k₂²)/2, T_c = k₁k₂, so
  T_s² = (T_p + T_c)/2): within 1.01·10⁻³ at every nanometre (T_s² ≈ 0.15) — the three curves are one film's
  [useful].
- A second digitisation by other hands (the review R-AB4b-DATA, its own reading of the drawing): single within
  8.7·10⁻⁵, crossed within 0.3 % at every nanometre; six of its points are pinned in the tests [useful].
- The printed numbers are the curves' means over 400–750 nm: single 38.3 %, parallel 29.6 %, crossed 0.0337 %
  [useful: confirms the reading of the axes].
- k₁, k₂ (`polariser_principal`): at 632.8 nm k₁ 0.7515, k₂ 2.74·10⁻⁵ (extinction 27 000 : 1); 550 nm 0.7844,
  2.69·10⁻⁵; 450 nm 0.7593, 1.35·10⁻³ (the sheet leaks in the violet, as H-sheets do); 400 nm 0.31.
- **[error in earlier]** design §3.4 (*estimate* k₁ 0.76, k₂ 0.0012, «an H-sheet's typical values»): this sheet's k₂ at
  632.8 nm is 44 times smaller, so two crossed sheets pass 0.0021 % of unpolarised light, not 0.091 %; a third sheet at
  45° between crossed ones passes 5.24 % (the design's 5.08 %; ideal 12.5 %): T = s³ − d²√(k₁k₂) in Mueller form,
  s = (k₁ + k₂)/2, d = (k₁ − k₂)/2. With this sheet's small k₂ the result is set by k₁ (the k₂ term 0.064 points of
  5.241 %); of the +0.16-point difference from the design, k₂ accounts for +0.34 and k₁ for −0.17 (each changed alone
  from the design's values; with the design's k₂ the k₂ term was 0.435 points, 8.6 % of the result).
  **[error in earlier]** (review S5): the first version said the 5.24 % was «k₁'s, nearly independent of k₂» — true
  for this sheet, not across the two values compared (the review's `response_checks/third_sheet.py`).

## 6. The colour chart — CHECKED against the dataset's file; identification CHECKED

Source: Zenodo record 5730472 (CC BY 4.0), `database for spectral estimation.xlsx` (sha256 ed665191c04c7668), sheet
«Spectral_SG140» (patch numbers 1–140, 400–700 nm every 10 nm); the measurement in the paper He, Liu, Xiao et al.,
Sensors 21, 7911 (2021) (Zenodo 5734079, CC BY 4.0, sha256 4ce70df6569e1395): «An X-Rite ColorChecker semigloss chart
(CCSG, 140 patches) …», «The spectral reflectance of all the patches was measured by a Konica Minolta CM2600D portable
sphere Spectrophotometer from 400 nm to 700 nm (under SCI measurement based on diffuse:8 geometry) at intervals of 10 nm
over the wavelength range.»

- The dataset has no layout; the SG carries the classic chart's 24 colours in its rows 2–5, columns E–J. With the
  numbers read row by row (14 (row − 1) + column), each of these 24 SG patches is nearest (RMS over 400–700 nm) to its
  own classic colour among BabelColor's averages of 30 classic charts (`CC_Avg30_spectrum_CGATS.txt`, read for this
  only: RMS 0.0010 (black) … 0.0437 (neutral 8); `chart_identify.py`, `chart_identify.txt`) [useful].
- The table in the module: the 24 rows as the cells' values (4 decimals); every value reproduced at its node (tests);
  the chart's own spread: «charts of the same colours differ» by up to 0.044 RMS from the 30-chart mean (stated).
- For S37's papers: white 9.5 (SG 61) 0.85–0.88 over 450–650 nm; red (49) 0.03 / 0.03 / 0.66 at 450 / 550 / 650 nm;
  green (48) 0.05 / 0.31 / 0.08; blue (47) 0.30 / 0.03 / 0.03.
- 400–700 nm only: a colour integrated over 380–780 nm needs the ends assumed by the world (W37; stated there).

## 7. Lamp lines — wavelengths CHECKED against a second NIST database and against SCHOTT

Sources: NIST, Handbook of Basic Atomic Spectroscopic Data (SRD 108; J. E. Sansonetti and W. C. Martin; «Last Update to
Data Content: November 2013»; doi:10.18434/T4FW23), «Strong Lines of …» pages
`physics.nist.gov/PhysRefData/Handbook/Tables/{mercury,sodium,helium,hydrogen,neon}table2.htm`, retrieved 2026-12-22
(sha256 4f4a84cda4534a37, 59a3f303bac6cdc2, 29ad3141f6939988, d1e2f6b482e63c31, 9ed3481ab2b34742); its introduction
(nist.gov/pml/handbook-basic-atomic-spectroscopic-data/basic-atomic-spectroscopic-data-handbook): «For all transitions
with wave numbers greater than 50,000 cm −1 the wavelengths listed are vacuum wavelengths; for those less than 50,000
cm −1 air wavelengths are given.»; «Unlike the other tabulated data, the relative intensities are not basic data and
must be used with caution. The relative intensities of the spectral lines observed for any element depend upon the
light source and excitation conditions.»

- In the engine (`core.data_optics.LAMP_LINES`, written by `make_literals.py`; changed by the response to review S2,
  §1): the neutral spectra Hg I, Na I, He I, H I in the Handbook's air section from 3500 to 8000 Å. Rows the Handbook
  prints within 1 Å of each other (a resolved fine structure, e.g. He's 587.56 nm, or a weak neighbouring line) are
  one line of the lamp; their wavelengths are kept, the main one (the largest printed intensity) first. Each line gets
  a class of this project's own: its printed intensities summed, divided by the spectrum's largest such sum in
  350–800 nm — «strong» from 0.25, «medium» from 0.05; weaker lines («weak») are left out, as are the ion lines and
  neon (the He-Ne laser's line is in `LASERS`). Kept: Hg 10 lines (365.0153 … 579.0663 nm, among them TIE-29's i, h,
  g, e), Na 2 (the D lines), He 8 (388.86 … 728.135 nm, among them d and r), H 4 (Hδ, Hγ, Hβ, Hα). Which lines the
  benches use (design §3.3: S37's Hg and Na lamps, «Hg lines» in the prism set, the glasses' lines h … r with d, F, C
  for dispersion; §3.4: the He-Ne laser): all of these are in. NIST's intensities, codes and reference keys are not
  reproduced.
- Second source: the Atomic Spectra Database (SRD 78), queries of 2026-12-22T16:03Z,
  `https://physics.nist.gov/cgi-bin/ASD/lines1.pl?spectra=Hg+I&limits_type=0&low_w=350&upp_w=800&unit=1&submit=Retrieve+Data&de=0&format=3&line_out=0&en_unit=0&output=0&bibrefs=1&page_size=15&show_obs_wl=1&show_calc_wl=1&unc_out=1&order_out=0&max_low_enrg=&show_av=2&max_upp_enrg=&tsb_value=0&min_str=&A_out=0&intens_out=on&max_str=&allowed_out=1&forbid_out=1&min_accur=&min_intens=&conf_out=on&term_out=on&enrg_out=on&J_out=on`
  and the same for Na I, He I, H I, Ne I (`show_av=2`: air wavelengths from 200 to 2000 nm; sha256 69e2bb489d975d2b,
  68fd8929c3e87cb8, 490e8eefd81971ed, 296443af51e681c1, 218ec36122b55133; kept outside the repository).
  `lines_vs_asd.py` (only differences and pass/fail written, `lines_vs_asd.txt`): every kept line's main component
  within 1.5 pm of an ASD observed line (25 of 25; Na within 0.1 pm; Hg up to 1.5 pm, the Handbook's older mercury source against
  the ASD's newer values, e.g. 546.0735 nm 1.50 pm above it); the other components of He's and H's resolved
  structures against the ASD's observed lines, which list some structures blended, up to their spread (34.5 pm, He
  587.6 nm); the He-Ne line within 0.01 pm.
- SCHOTT's spectral lines (TIE-29, Tab. 1, `materials.LINES_NM`, the wavelengths at which glass makers print indices)
  against these: e 546.074 (Hg 546.0735), g 435.8343 (Hg 435.8328: 1.5 pm), h 404.6561 (404.6563), i 365.0146 (365.0153),
  d 587.5618 (He 587.56148: 0.3 pm), r 706.5188 (He 706.51771: 1.1 pm), C 656.2725 (one of H-α's three components,
  656.27248), D 589.2938 (the mean of Na's D lines, 589.2937), F 486.1327 (inside H-β's three components,
  486.12786–486.13615 nm; the first version's intensity-weighted mean, 486.1329, used the Handbook's intensities, no
  longer kept) [useful: the two catalogues agree; the C and F lines are specific fine-structure readings, not the
  lines' centroids].

## 8. Lasers

- LD Didactic (leybold-shop.com, read 2026-12-22): 471 791 «Diode laser, 635 nm, 1 mW» (sha256 of the page
  8f4a5eb989fa3c0d): «Laser class 2 according to DIN EN 60825-1:2003 | Initial power: max. 1 mW | Wavelength: 635 nm |
  Beam diameter: 2 mm | Beam divergence: 0.5 mrad | Polarisation, linear: 100 : 1»; 471 792 «Red diode laser < 1 mW»
  (c1680dd91a3de6d8): «Output power: max. 1 mW | Wavelength: 635 nm | Polarization: linear | Beam diameter: 3 mm |
  Beam divergence: 0.9 mrad». No tolerance printed.
- **[error in earlier]** design §3.4 «a red diode laser (650 nm nominal …)»: LD's own diode lasers are 635 nm. W38
  takes 635 nm (LD's bench) — or a named 650 nm module with its sheet; the Lab's way «the diode laser's nominal 650 nm
  taken as known» becomes «635 nm taken as known» (a diode's lasing wavelength differs from part to part and with
  temperature; no maker's band is printed — an assumption the world states).
- 471 791's «Polarisation, linear: 100 : 1» matters for S38's Malus lab: with the HN38-type analyser the laser's own
  1 % cross-polarised power, not the sheet's k₂, sets the minimum (k₂/k₁ ≈ 4·10⁻⁵) [useful].
- He-Ne: Ne I 6328.1646 Å (air; Handbook); the ASD's observed line agrees within 0.01 pm (`lines_vs_asd.txt`).

## 9. Open items (for STATUS)

1. The colour chart is one SG chart's measurement (not X-Rite's own data, which is not published under a usable
   licence): the patches' names by identification (§6) [neutral].
2. Rubin's index is a light crown's, not a measured float glass's; a pane's n is a band of about 0.01 [neutral].
3. BOROFLOAT 33's printed n_F − n_C disagrees with its printed indices (§2.2) [neutral].
4. The polariser sheet's curves are from a reseller's sheet («HN38 replacement»), digitised; the parallel curve
   confirms them within 10⁻³ [neutral].
5. NIST SRD terms (§1): the reproduction clause asks for permission; the engine keeps only the benches' wavelengths
   with its own classes. Open for the owner: whether to ask NIST's SRD programme for permission (full tables), and the
   same question for the older SRD 69 water data in `core.data` [neutral, open].
6. The colour chart's identification in the test suite is by the patches' names in CIELAB (276 of 276 swaps of two
   names caught); the record's identification against BabelColor's 30-chart means (§6) is the finer one and stays
   outside the suite (BabelColor's spectra may not be reproduced) [neutral].
