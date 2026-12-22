# Internal review: AB4-b engine step E-DATA (optical data for the optics worlds), 2026-12-22

**Status: awaiting processing.** Reviewer: an independent internal session (subagent); not the builder. Per
`reviews/README.md` the reviewer does not process, respond to or archive this review.

**Scope (only what is new or changed against 5005638).** The snapshot `ab4/edata/snap` against `git archive 5005638`:
new `lfphys/lfphys/core/data_optics.py`, `lfphys/tests/test_optics_data.py`, `lfphys/sources/optics_data_2026-12-21.md`
and its folder `lfphys/sources/optics_data_2026-12-21/`; changed `lfphys/lfphys/core/data.py` (soda-lime by Rubin,
BOROFLOAT 33, DURAN n_d), `lfphys/lfphys/core/optics/materials.py` (forms `power`, `table_n`),
`lfphys/tests/test_materials.py`, `lfphys/lfphys/locales/ru.json` (37 new msgids, 2 replaced). Hashes of the reviewed
files: `reviewed_files.sha256`. Design read: `explore_AB4_2026-12-19_design.md` §3.1–3.4. The builder's notes were read
only after the findings below had been formed.

**Method.** Every source was downloaded again by the reviewer (generic client name, no personal identifier) into a
notes folder outside the repository, and compared with the module by scripts written independently of the builder's
(`scripts/`, each with SPDX lines and `--help`; outputs in `out/`). Runs in Docker, image `lfphys-viz`, `--cpus 2
--memory 4g --cpuset-cpus 10-11`, the snapshot or a copy of it mounted read-only at `/lf`. Text of the PDFs by poppler's
`pdftotext -layout` / `pdftocairo -svg` (host), read by the scripts in the container. Mutants only on a copy
(`scripts/mutants.py`).

Counts: **error 0, should-fix 6, nit 7.**

---

## What was confirmed (with numbers)

| item | check | result |
|---|---|---|
| SCHOTT filter sheets RG610, VG9, BG25, GG495 | `check_schott_filters.py` against the re-downloaded collection (now stamped «Version December 2026», sha256 d4da54e895261a9e, ModDate 2026-12-21; the sheets' status dates unchanged) | P_d, d_ref, status, Sellmeier B, C and range, printed n, the whole D65/A colour table and **every τᵢ row to 1200 nm equal** (VG9, BG25 101/101); RG610, GG495: 89/89 module rows equal, but 12 printed rows missing (finding S1) — `out/schott_filters.txt` |
| Bouguer–Lambert, P_d | SCHOTT pocket catalogue eq. 2, 6, 7 (quotes found in the builder's text copy) | τᵢ,d1 = τᵢ,d2^(d1/d2); P = 2n/(n²+1) is the incoherent two-face slab transmittance (1−R)/(1+R), absorption neglected; τ = P_d τᵢ is SCHOTT's own approximation, so stated. Correct |
| Polariser digitisation | `redigitise_polariser.py`: own reading of the SVG (axes from the black tick strokes: 15 x ticks every 25 categories, 361 one-nanometre categories 400–760 nm, vertices at category centres, half a category right of the ticks — the builder's −0.5 offset is right) | single: max \|Δ\| 8.7·10⁻⁵ over 400–760 nm; crossed: max relative 2.9·10⁻³; parallel (dash centres, coarse method) agrees within 5·10⁻⁴ where the curve is flat (600–758 nm), differs up to 0.005 at the steep violet end, where the module's value is the one consistent with T_s² = (T_p+T_c)/2 — `out/polariser.txt` |
| k₁, k₂ | from the module and from the re-digitised curves | 632.8 nm: k₁ 0.7515, k₂ 2.74·10⁻⁵ (crossed 2.05·10⁻⁵ → 0.0021 %); 550 nm 0.7844, 2.69·10⁻⁵; 450 nm 0.7593, 1.35·10⁻³. Roots of k² − 2T_s k + T_c = 0 correct; Malus closed form ((k₁²+k₂²)cos²θ + 2k₁k₂ sin²θ)/2 and the three-sheet s³ − d²√(k₁k₂) checked by hand: 5.242 % |
| ColorChecker values | `check_colorchecker.py`: the workbook (re-downloaded, md5 ca2c40f9… as Zenodo lists, sha256 ed665191c04c7668) read with the standard library | 24 rows × 31 values equal to the cells rounded to 4 decimals (max \|Δ\| 0) |
| ColorChecker identification | independent of BabelColor: each SG patch's sRGB under a 6504 K Planck source (engine CMF fit) against the classic chart's published nominal sRGB | **24 of 24 nearest to their own name**; margins: own 1.5–24.8, next ≥ 30 (8-bit units) — `out/colorchecker.txt` |
| Zenodo licence | record API `metadata.license.id` | `cc-by-4.0`; creators Zhen Liu, Kaida Xiao, Michael R. Pointer, Qiang Liu, Changjun Li, Ruili He, Xunjun Xie; 2021-11-26 |
| NIST lines | `check_nist_lines.py` on the five «Strong Lines» pages re-downloaded | Hg I 11, Na I 19, He I 36, H I 11, Ne I 81: **158/158 equal** (wavelength text, intensity, codes, reference); sections: vacuum below 2000 Å, air above (the Handbook's 50 000 cm⁻¹ rule); ion lines left out: 13, 13, 5, 0, 42 — `out/nist_lines.txt` |
| Rubin κ | `check_rubin.py`: the module's 106 rows against refractiveindex.info's Rubin-clear.yml (re-downloaded, sha256 73139b7cc4ed0af9 = the record's) and against the scan's OCR (sha256 aaf2d166a3cdef8b = the record's) | 106/106 equal to the yml; the 78 rows this reviewer's OCR regex reads cleanly agree 78/0; Table 2's n = eq. (7) rounded at every readable row except the 3.50 µm tie — `out/rubin.txt`; eq. (7)'s coefficients as in the yml's `formula 5` |
| BOROFLOAT 33 | SCHOTT's technical-details page and the «Optical Properties» brochure re-downloaded (brochure sha256 aa4bb1dd713e308e = the record's) | the six five-decimal indices, n_d 1.47140, ν_e 65.41, «71.4 x 10-4», the brochure's twelve wavelengths and three-decimal n, V 92.8 … 91.9 % (0.7–11 mm) as quoted; ν_e from the indices 65.437 |
| DURAN n_d 1.473 | web search of SCHOTT documents (not re-downloaded) | 1.473 at 587.6 nm in several SCHOTT DURAN documents |
| LD lasers | leybold-shop 471 791 / 471 792 | «Wavelength: 635 nm» for both; 471 791 «linear polarisation 100:1» |
| [error in earlier] 650 → 635 nm | design §3.4 «(650 nm nominal: its sheet read in E-DATA)» | the design's value was a placeholder for this step; LD's two diode lasers print 635 nm: the correction stands |
| [error in earlier] k₂ | design §3.4 *estimate* k₁ 0.76, k₂ 0.0012 | the real sheet's k₂ at 632.8 nm is 2.74·10⁻⁵ (44× smaller); crossed 0.0021 % not 0.091 %: stands. Its explanation of the third sheet does not (S5) |
| Tests | `test_optics_data.py`, `test_materials.py`, `test_glasses.py` on the snapshot | 288 passed; `test_boundary`, `test_i18n_engine`, `test_layers` 449 passed |
| Source scripts | the nine scripts of `sources/optics_data_2026-12-21/` | SPDX lines present, `python -I <script> --help` exits 0 for all; no private paths or e-mail addresses in the new files |
| RU | the 37 new msgids read | complete and in Russian; no English leaking in apart from names (Liu, SCHOTT, Knight Optical) |

Not re-checked: the one-off CIE colour run (§4 of the record; CC BY-SA tables outside the repository) — the transcription
it was meant to confirm was checked directly above.

---

## Should-fix

### S1. RG610 and GG495: the sheets' rows 200–310 nm were dropped by the parser; the module refuses wavelengths the sheet covers, and a test pins the refusal

- **Where:** `lfphys/lfphys/core/data_optics.py:103-104` (RG610_TAU starts at 320), `:403-404` (GG495_TAU starts at
  320), docstring `:18-19`; `lfphys/tests/test_optics_data.py:281` (`D.filter_internal_transmittance("RG610", 300.0)`
  must raise); cause: `lfphys/sources/optics_data_2026-12-21/parse_schott_filters.py:48`, the regex
  `([0-9],[0-9]{3}E[-+][0-9]{2})` matches only four-digit mantissas.
- **Evidence:** the RG610 and GG495 sheets print rows 200–310 nm as «< 1,0E-05» (two digits) and from 320 nm as «<
  1,000E-05» (`out/schott_filters.txt`: «source 101 (<= 1200 nm), module 89, source first (200.0, True, '1.0E-05')»).
  VG9 and BG25 print four digits throughout and are complete from 200 nm. So `range_nm` is (320, 1200) for the
  longpass glasses against (200, 1200) for the bandpass ones; `filter_internal_transmittance("RG610", 300)` raises
  `material.out_of_range` although the sheet states τᵢ < 1·10⁻⁵ there. Nothing in the record says the rows were left
  out. (No value is wrong; a world's UV end — e.g. a lamp spectrum or a 300–400 nm sweep across all four filters —
  fails for two of them.)
- **Fix:** accept any mantissa length (`[0-9],[0-9]+E`), regenerate the two literals from 200 nm (each «<» row's own
  printed digits give its precision), change the refusal test to e.g. 190 nm, and add a test that the four tables
  start at the sheets' first printed row.

### S2. NIST SRD terms: the record quotes NIST's copyright statement but not its reproduction clause; 158 lines with the Handbook's intensities, codes and references are reproduced (plus the ASD's values in a committed output)

- **Where:** `lfphys/sources/optics_data_2026-12-21.md:27-31` (§1, NIST), `:256` (open item 5);
  `lfphys/lfphys/core/data_optics.py:943-1117` (`LAMP_LINES_TEXT`), `:1428-1443`;
  `lfphys/sources/optics_data_2026-12-21/lines_vs_asd.txt` (the ASD's observed wavelengths for every line).
- **Facts:** NIST's «Public Law» page for SRD (www.nist.gov/srd/public-law, read 2026-12-22): «Standard Reference Data
  (SRD) are copyrighted by the U.S. Secretary of Commerce on behalf of the United States of America» and «None of our
  SRD may be reproduced, stored in a retrieval system or transmitted, in any form or by any means, … without prior
  permission»; the Act lets the Secretary «authorize the reproduction and publication thereof by others». NIST's
  «Copyright, Fair Use, and Licensing Statements» page (the one the record cites) gives the permissive terms only for
  data «not covered by the Standard Reference Data Act» and says nothing about SRD beyond the notice. Neither page says
  how individual values are treated. The Handbook pages themselves carry no notice. What the module takes is not a few
  facts: it is the Handbook's own selection (its «strong lines» of five spectra in a band), with its normalised
  intensities (1000 for the strongest), its codes and its reference keys, row for row as printed — the editorial part
  of the compilation. The record's precedent, SRD 69 (water, `core.data`), predates this step and is outside its scope;
  the same reading applies to it.
- **Risk:** a public repository republishing a portion of an SRD compilation, against the literal terms, without the
  permission those terms ask for. Whether wavelengths as facts are protectable is a legal question the review does
  not answer; the record should not present the terms as settled by omission.
- **Fix (owner's decision):** quote the reproduction clause in §1 and in the open item; then either (a) ask NIST's SRD
  programme for permission to include the 158 rows (record the answer), or (b) keep only what the worlds use — the
  few wavelengths of each lamp's visible lines, as facts with the Handbook and the primary references cited (BAL50,
  SS04, M02 …), without the Handbook's intensity scale and codes — and take relative intensities from a primary
  paper or state them as the world's assumption; drop the ASD values from `lines_vs_asd.txt` (keep the differences).
  Until decided, list it in STATUS as open, not [neutral].

### S3. The CC BY 4.0 colour-chart data sit under the project's noncommercial licence without being named as third-party material; the attribution lacks the licence link and the note of the excerpt

- **Where:** `lfphys/lfphys/core/data_optics.py:1-2` (SPDX `LicenseRef-lfphys-Research-1.0` for the whole file),
  `:34-39`, `:78-79`, `:910-938` (`COLORCHECKER_SG_LIU`), `:1416-1427`; `NOTICE` (unchanged; it names three.js as
  the only third-party material); `lfphys/sources/optics_data_2026-12-21.md:36-38`.
- **Facts:** the Zenodo record's licence is `cc-by-4.0`. CC BY 4.0 §3(a) asks, when the material is shared, for the
  creators' identification, a notice that refers to the licence with its text or URI, a URI to the material where
  reasonably practicable, and an indication if the material was modified (here: 24 of the 140 SG rows, values
  unchanged); §2(a)(5)(B) forbids imposing additional or different terms that restrict the recipients' rights in the
  licensed material. `LICENSE.md` §1.1 excludes from the «Software» only «third-party components named in the file
  NOTICE»; the data are not named there, so the file's SPDX line and the repository's terms read as if the 24 rows
  were licensed noncommercially. The module's basis line names the authors, the DOI and «CC BY 4.0» — most of §3(a),
  but no licence URI and no note of the excerpt.
- **Fix:** name the dataset in `NOTICE` as third-party data under CC BY 4.0, not under the project's licences (title,
  creators, DOI/URL, `https://creativecommons.org/licenses/by/4.0/`, «excerpt: SG patches 19–24, 33–38, 47–52, 61–66,
  values unchanged»), and put the same line (with the licence URI) beside `COLORCHECKER_SG_LIU`; optionally mark the
  block with an SPDX snippet (`SPDX-SnippetBegin` / `SPDX-License-Identifier: CC-BY-4.0`). The same question applies to
  the refractiveindex.info material (CC0 — no condition, nothing to do).

### S4. The tests do not catch transcription or identification errors; two `checked` texts claim more than the tests do

- **Where:** `lfphys/tests/test_optics_data.py:62-71, 98-108, 177-190, 296-302, 353-365, 391-404`;
  `lfphys/lfphys/core/data.py:290-291` (`soda_lime_rubin` «checked: against the report's scan: … κ of the clear glass at
  every row (lfphys/tests/test_optics_data.py)»); `data_optics.py:1398-1400`.
- **Evidence (`out/mutants.txt`, each mutant on a copy, the two test files run):** survived — a transposed digit in
  RG610's τᵢ at 610 nm (5.164 → 5.146E-01) and in VG9's at its 530 nm peak; Rubin's κ at 0.65 µm (8.371 → 8.731E-7);
  BOROFLOAT 33's three-decimal node at 1014 nm (1.463 → 1.462); a value of the red patch (0.673 → 0.637); the names
  «magenta» and «cyan» swapped; the crossed curve at 633 nm (2.019 → 2.910e-05, i.e. k₂ +44 %); He's d line
  (5875.6148 → 5875.6184 Å); RG610's B1 (1.2549 → 1.2594); `filter_below_limit` reading only the left node of an
  interval; the `table_n` nodes' precision set to five decimals for all. Killed — the Bouguer ratio inverted, P as one
  face's transmittance, a wrong exponent in κ, the 650 nm laser, the power-form derivative, the Hg green line, the
  lamp range, RG610's printed x under A, the polariser's single curve. (The mutant «k₂ by the cancelling root» survived
  as expected: it differs only by round-off.) The tests compare each table with itself (nodes reproduced), so a
  wrong transcription stays green; the transcription and identification checks live only in the sources' scripts,
  which are not run by the suite. The κ «at every row» against the scan is done by `rubin_check.py` (98 rows by script,
  8 by eye), not by the test file the `checked` text names.
- **Fix:** add the printed values as literals in the tests, quoted from the sources (as `test_borofloat_nodes_as_printed`
  already does for the page's six indices): a handful of τᵢ per glass including the steep edges, Rubin's κ at several
  rows across the range, the brochure's 296.7/365.0/852.1/1014.0/1529.6 nm indices, a few reflectances per patch, the
  He and Ne lines used by worlds; an identification test that does not need BabelColor (e.g. the patch's hue under a
  Planck source against the classic chart's published nominal colours, as `scripts/check_colorchecker.py` does: 24/24,
  margin ≥ 5 units); spot values of the digitised crossed curve from an independent reading (this review's
  `out/polariser.txt`: 550, 632.8/633, 700 nm, within 1 %); `filter_below_limit` between nodes (RG610 565 nm True,
  575 nm False). Reword `soda_lime_rubin`'s `checked` to name `rubin_check.py` for the scan comparison.

### S5. The record's explanation of the third sheet is wrong: the change from the design's 5.08 % to 5.24 % comes mostly from k₂

- **Where:** `lfphys/sources/optics_data_2026-12-21.md:176-179` («a third sheet at 45° between crossed ones passes
  5.24 % (the design's 5.08 %; ideal 12.5 %) — the latter is k₁'s, nearly independent of k₂ (s³ − d²√(k₁k₂) in
  Mueller form)»).
- **Evidence:** T = s³ − d²√(k₁k₂). Real sheet at 632.8 nm (k₁ 0.7515, k₂ 2.74·10⁻⁵): s³ 5.306 %, d²√(k₁k₂) 0.064 %,
  T 5.242 %. Design (0.76, 0.0012): 5.513 − 0.435 = 5.079 %. Changing k₂ alone (0.76, 2.74·10⁻⁵): 5.422 % (+0.34);
  changing k₁ alone (0.7515, 0.0012): 4.908 % (−0.17). With the design's k₂ the k₂ term was 8.6 % of the result; it is
  1.2 % only with the real sheet's k₂. So the third sheet is «nearly independent of k₂» for this sheet, not across the
  two values compared. This matters for W38's Lab way «an ideal sheet assumed» and its stated numbers.
- **Fix:** «— with this sheet's small k₂ the result is set by k₁ (the k₂ term 0.064 points); of the 0.16-point
  difference from the design, k₂ accounts for +0.34 and k₁ for −0.17».

### S6. The filter docstring says the filter sheets give wavelengths in air; they do not say so

- **Where:** `lfphys/lfphys/core/data_optics.py:11-13` («Wavelengths are in nanometres at the interface, in air where
  the source says so (the filter glasses' and the lamp lines')»).
- **Evidence:** the collection's text (re-downloaded, pages 1–10 and the four sheets) contains no statement of air or
  vacuum wavelengths; the pocket catalogue (builder's copy, German) speaks of the glass–air interface for the
  reflection loss only. The lamp lines are stated as air by the Handbook (correct).
- **Fix:** «in air for the lamp lines (the Handbook says so); not stated by SCHOTT for the filter sheets (≈ 0.15 nm at
  550 nm, far below the edges' ±6 nm)». (Severity: a statement attributed to a source that the source does not make;
  numerically negligible.)

---

## Nits

- **N1** `lfphys/tests/test_optics_data.py:69`: the comment quotes «1.00 «4.379x10-6»»; the scan prints 4.591x10-6 at
  1.00 µm (the module has 4.591E-6) and 4.379 occurs nowhere in the report's text layer. The comment is unused by the
  loop below it; correct or remove it.
- **N2** `data_optics.py:1433-1434` (validity of `lamp_lines_nist`): «to three decimals in Å its sources state an
  uncertainty below 0.001 Å» is the Handbook's statement for [RCWM80] only; Hg's lines (BAL50, three decimals) differ
  from the ASD by up to 0.015 Å (record §7). Say «for [RCWM80]» or drop the clause (the next clause already gives the
  1.5 pm agreement).
- **N3** `data_optics.py:15, 75, 100`, record `:108-110`: SCHOTT re-issued the collection on 2026-12-21 (now «Version
  December 2026», sha256 d4da54e895261a9e, the same URL); the four sheets and all values checked here are unchanged.
  The record's sha256 and «June 2026» identify the copy read; add that the URL serves re-stamped issues.
- **N4** `data_optics.py:1369-1372`: when `lo_nm > hi_nm` inside 350–800 (e.g. 600, 500) the refusal reads «λ = 600 nm
  lies outside its data, 350–800 nm», which is false; give a separate message or code for an empty range.
- **N5** Documentation not updated in the snapshot: `lfphys/README.md` (module catalogue: no `core.data_optics` row,
  the `core.optics.materials` row without the two new materials and forms), `lfphys/LAYERS.md`, `STATUS.md`,
  `lfphys/PLAN.md` (AGENTS.md §3 rule 12). The builder prepared these texts for the integrator; noted so that they go
  in with the merge, with S1–S6 reflected.
- **N6** `data_optics.py:1185-1213`: at a bound node with `d_mm = 0` the function returns 1 while
  `filter_below_limit` still says «upper bound». Harmless; `filter_below_limit` could take `d_mm` and answer False for
  d = 0.
- **N7** Licence facts for the owner, no change needed unless the owner wants one: SCHOTT (filter sheets, BOROFLOAT 33,
  DURAN) and Knight Optical publish copyrighted data sheets («Knight Optical (UK) Limited ©»; trade marks «KNIGHT
  OPTICAL»); the engine takes the numbers (SCHOTT: four glasses' tables, as for the optical glasses before; Knight: the
  three curves of one chart, digitised in full, 361 × 3 numbers). Under UK/EU law the curve's data are facts and a
  single chart is unlikely to be a protected database; a substantial extraction of SCHOTT's database (many glasses)
  could be. The names are used factually. LD Didactic: three facts per laser. BabelColor's spectra are only read
  (chart_identify.txt carries RMS distances, not their spectra) — consistent with their «May link to but not
  replicate». The CIE tables (CC BY-SA) are kept outside the repository — consistent with AGENTS.md §3 rule 8's
  one-off tier.

---

## Files of this review

- `scripts/check_schott_filters.py` → `out/schott_filters.txt`
- `scripts/redigitise_polariser.py` → `out/polariser.txt`
- `scripts/check_colorchecker.py` → `out/colorchecker.txt`
- `scripts/check_nist_lines.py` → `out/nist_lines.txt`
- `scripts/check_rubin.py` → `out/rubin.txt`
- `scripts/mutants.py` → `out/mutants.txt`
- `reviewed_files.sha256`: the reviewed files of the snapshot.

The downloads (SCHOTT collection and BOROFLOAT 33 pages, Knight's PDF and its SVG, the Zenodo workbook, the five NIST
pages, Rubin's scan and the refractiveindex.info file) are kept outside the repository, in the reviewer's notes folder;
each script takes their paths as arguments.
