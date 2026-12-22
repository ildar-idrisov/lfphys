# Response to review R-AB4b-DATA: the engine step E-DATA (optical data for AB4-b)

**Processed 2026-12-22** by step PDATA, a subagent that wrote neither the review nor the reviewed code (`../../README.md`,
rule 1 for responding). Worked in the step's snapshot (5005638 + E-DATA + this processing); the integrator merges it.
The review's text and scripts are kept as delivered; its scripts needed no path change after the move (they take
their inputs as arguments). Two decisions were taken by the integrator under the owner's delegation of 2026-12-19
(`AGENTS.md` §1) and are applied here: S2 by the conservative path, S3 as named below.

**Decisions: 13 findings (6 should-fix, 7 nits): 11 fixed, N5 handed to the integrator's merge (texts prepared), N7
rejected (no change needed, reason below).** One part goes to `../../STATUS.md` as open for the owner (S2: whether to
ask NIST for permission, and the same question for the older SRD 69 water data). Numbers taken from the review were
recomputed before use (S5: +0.343 / −0.172 points, the review's +0.34 / −0.17). Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --memory 4g --cpuset-cpus 10-11`, containers
`lf-ab4-pdata-*`, the snapshot mounted at `/lf`; the downloads (the builder's and the reviewer's) mounted read-only
from the notes folders outside the repository. NIST's two terms pages read again for S2 (generic client, no personal
identifier). The response's checks are in `response_checks/` (each script with SPDX lines and `--help`; outputs in
`response_checks/out/`):

| script | output | what |
|---|---|---|
| `regen_compare.py DL WORK` | `out/regen_compare.txt` | S1, S2: the corrected parser and the new lamp-line writer regenerate every literal table of `core.data_optics` from the builder's downloads; block by block against the module: **all identical** (RG610, GG495 now 101 rows each) |
| the review's `scripts/check_schott_filters.py` | `out/schott_filters_after.txt` | S1 on the reviewer's own re-download (December 2026 issue): all four sheets 101/101 rows, every value equal |
| `lines_against_handbook.py EL=FILE …` | `out/lines_against_handbook.txt` | S2: the reduced line table against the reviewer's re-downloaded Handbook pages with the review's parser, grouping and classes recomputed independently: Hg 10, Na 2, He 8, H 4 lines, **all equal**; the He-Ne line printed on the neon page |
| `lfphys/sources/optics_data_2026-12-21/lines_vs_asd.py` (rewritten) | `lfphys/sources/optics_data_2026-12-21/lines_vs_asd.txt` | S2: only differences and pass/fail against the ASD: 25 of 25 lines (main components) within 1.5 pm; the He-Ne line within 0.01 pm |
| `chart_spots.py XLSX_DIR` | `out/chart_spots.txt` | S4: the chart's spot values for the test read from the workbook (the review's reader; SG numbers from the layout rule, not from the module): equal to the test's literal |
| `chart_swaps.py` | `out/chart_swaps.txt` | S4: the name-based identification of the chart's patches: the identity breaks no condition; **276 of 276 swaps of two names caught** |
| the review's `scripts/check_colorchecker.py` | `out/colorchecker_after.txt` | the review's sRGB identification on the processed module: 24 of 24, values equal |
| `third_sheet.py` | `out/third_sheet.txt` | S5: the third sheet's two terms and the split of the change |
| `mutants_after.py CLEAN WORK` | `out/mutants_after.txt` | S4: the review's 22 mutants (its list imported unchanged; 2 re-targeted at the replaced text) and 14 of the response's, each run with and without the digest test |
| pytest | `out/tests_related.txt`, `out/tests_legal.txt`, `out/tests_full.txt`, `out/tests_final_rerun.txt` | the related suites; the player's licence page (serves `NOTICE`); the whole engine suite |

Results in brief: the related suites (`test_optics_data`, `test_materials`, `test_glasses`, `test_i18n_engine`,
`test_layers`, `test_codes`, `test_licences`, `test_boundary`, `test_colour`, `test_polarization`, `test_interfaces`)
979 passed; the whole engine suite **4067 passed, 23 skipped** (4 warnings, as before; 46 min 44 s; `out/tests_full.txt`); after the last docstring edits the step's and the i18n, boundary and licence tests again 383 passed (`out/tests_final_rerun.txt`); the review's mutants 20 of 21 killed (the survivor equal to round-off), the response's 14 of 14 (S4).

## Findings

### S1 (should-fix) RG610's and GG495's rows 200–310 nm dropped — **fixed** [error in earlier]

The parser's pattern read only four-digit mantissas; RG610 and GG495 print «< 1,0E-05» from 200 to 310 nm. Now any
mantissa length (`lfphys/sources/optics_data_2026-12-21/parse_schott_filters.py`, with a comment); the two literals
regenerated from 200 nm, each «<» row with its own printed digits (`1.0E-05`), so all four tables span 200–1200 nm,
101 rows. The refusal test moved to 190 nm; new test `test_filter_tables_start_at_the_sheets_first_row` (all four start
at 200 nm with 101 rows; RG610's and GG495's rows 200–310 nm are bounds printed «1.0E-05», 320 nm «1.000E-05»; 300 nm
is a bound of 1·10⁻⁵). The module's docstring and the record §3 say so.

Verified: `out/regen_compare.txt` (every other literal regenerated identically, the two tables gained exactly the 12
rows); the review's own `check_schott_filters.py` on its re-download: 101/101 for all four (`out/schott_filters_after.txt`;
the review's `out/schott_filters.txt` had 89). Mutants `s1_row_dropped`, `s1_bound_text` killed.

### S2 (should-fix) NIST SRD terms; 158 Handbook rows with intensities, codes, references — **fixed** (integrator's decision: the conservative path) [error in earlier]; permission question → STATUS (open, for the owner)

- **The terms, quoted in full** in the record §1: the «Public Law» page's notice, including «None of our SRD may be
  reproduced, stored in a retrieval system or transmitted, in any form or by any means, electronic, mechanical,
  photocopying, recording or otherwise, without prior permission.», and the Act's Section 6 excerpt; the «Copyright,
  Fair Use, and Licensing Statements» page's SRD section (the statement SRD products should carry), and that its
  permissive terms are given for data «not covered by the Standard Reference Data Act». Both pages re-read
  2026-12-22 (sha256 prefixes in the record). The review's quotes were checked against them.
- **What the engine keeps:** only the wavelengths (air) of the lines the benches use, each cited to the Handbook (SRD
  108) as its source, with a coarse class of this project's own instead of NIST's intensities. Lines: the neutral
  spectra **Hg I, Na I, He I, H I** between 350 and 800 nm whose class is «strong» or «medium». The class: a line's
  printed intensities summed over the rows the Handbook prints within 1 Å of each other (a resolved fine structure or
  a weak neighbouring line, which a school spectroscope sees as one line), divided by the spectrum's largest such sum
  in 350–800 nm; «strong» from 0.25, «medium» from 0.05, the rest («weak») left out. Kept: **Hg 10** (365.0153,
  365.4836, 366.3279, 404.6563, 433.9223, 434.7494, 435.8328, 546.0735, 576.9598, 579.0663 nm), **Na 2** (588.9950,
  589.5924), **He 8** (388.86, 402.62, 447.15, 501.57, 587.56, 667.82, 706.52, 728.135 nm, with their resolved rows),
  **H 4** (Hδ 410.174, Hγ 434.0462, Hβ 486.13, Hα 656.28 nm, with their resolved components). Why these: design §3.3
  (S37's Hg and Na lamps, «Hg lines» in the prism set, the glasses' lines h … r with d, F, C for dispersion, a line in
  the rainbow set) and §3.4 (the He-Ne laser); every TIE-29 line of an atom (i, h, g, e, d, r, C, F, D) is among them.
  Neon's 81 lines are gone; the He-Ne line stays in `LASERS` (the Handbook's 6328.1646 Å). Not reproduced: the
  Handbook's intensity scale, its codes, its reference keys, its selection as a whole.
- **API** `lamp_lines(element, lo_nm=380, hi_nm=780, min_class="medium")` → dicts `lambda_nm`, `text`, `strength`,
  `components`, `spectrum` (no `intensity`, `codes`, `ref`); `LINE_CLASSES`; `LAMP_SPECTRA` without Ne; the table
  `LAMP_LINES` (was `LAMP_LINES_TEXT`), written by `make_literals.py`. No world used the old API yet.
- **The ASD's wavelengths** are no longer reproduced: `lines_vs_asd.py` writes only differences and pass/fail; the
  record's and the module's ASD values (546.0750 nm, 632.81646 ± 0.00004 nm) became differences.
- **For the owner** (STATUS, open): asking NIST's SRD programme for permission would allow the full tables; the older
  SRD 69 water data in `core.data` has the same question and is not changed here.

Verified: `out/lines_against_handbook.txt` (the table equals what the reviewer's pages give under the stated rule,
recomputed independently: 4 of 4 spectra), `out/regen_compare.txt` (the writer reproduces the table),
`lines_vs_asd.txt` (25 of 25 within 1.5 pm). Tests: `test_lamp_lines_spot_values_as_printed` (quoted Handbook
wavelengths, He's d components, H-α's components, the He-Ne text), `test_lamp_lines_reproduce_no_nist_intensities_codes_or_references`
(each row holds only wavelengths and a class), `test_lamp_lines_api`, `test_schott_lines_are_nists_lines` (F now inside
H-β's components: the intensity-weighted mean needed NIST's intensities). Mutants `hg_line*`, `he_line`, `line_class`,
`line_component`, `he_r_digit`, `na_d1`, `lamp_range*` killed.

### S3 (should-fix) the CC BY 4.0 colour-chart excerpt not named as third-party data — **fixed** (integrator's decision)

`NOTICE` (repository root) and `lfphys/NOTICE` gained a paragraph «Third-party data included under its own licence
(not under the licences above)»: the dataset's title, its seven creators, Zenodo 2021, `https://doi.org/10.5281/zenodo.5730472`,
CC BY 4.0 with `https://creativecommons.org/licenses/by/4.0/`, «An excerpt: 24 of its 140 rows (… SG patches 19-24,
33-38, 47-52 and 61-66 …), values unchanged», and where it is. Beside `COLORCHECKER_SG_LIU`: an SPDX snippet
(`SPDX-SnippetBegin`, `SPDX-SnippetCopyrightText` with the creators, `SPDX-License-Identifier: CC-BY-4.0`,
`SPDX-SnippetEnd`) with the same attribution line; the module's docstring and basis carry the licence URI and «an
excerpt: 24 of 140 rows, values unchanged»; the record §1 explains CC BY 4.0 §3(a) and §2(a)(5)(B). The creators and
title were read from the Zenodo record's metadata.

Verified: `test_boundary` (the file's own SPDX lines still first), `test_licences`, the related suites pass; the
player's `/legal` test (`visualizations/tests/test_server.py::test_the_licence_page_serves_the_licences_and_notices`,
`out/tests_legal.txt`) passes with the new `NOTICE`.

### S4 (should-fix) the tests did not catch transcription or identification errors — **fixed**

New tests (in `lfphys/tests/test_optics_data.py`), each with the source's printed text quoted:
- `test_rubin_kappa_spot_values_as_printed`: Rubin's κ at 10 rows across 0.31–4.60 µm as the scan's text layer reads
  them; `test_borofloat_brochure_nodes_as_printed`: the brochure's 296.7/365.0/852.1/1014.0/1529.6 nm indices;
  `test_borofloat_nodes_carry_their_printed_precision`: `table_n`'s per-node precision (5·10⁻⁴ / 5·10⁻⁶);
- `test_filter_spot_values_as_printed`: 28 τᵢ values of the four sheets including the steep edges, and every
  Sellmeier coefficient as printed; `test_filter_below_limit_between_nodes_and_without_glass` (RG610 565 nm True,
  575 nm False, d = 0 False); `test_filter_below_limit_reads_both_nodes_of_an_interval` (a synthetic falling edge:
  the four sheets have none between 200 and 1200 nm);
- `test_polariser_against_an_independent_reading`: the single and crossed curves at six wavelengths against the
  review's own digitisation (`out/polariser.txt`), within 2·10⁻⁴ and 1 %;
- `test_chart_spot_values_as_in_the_workbook`: each patch's SG number and its cells at 450, 550, 650 nm read from the
  workbook (by `chart_spots.py`, not from the module); `test_chart_patches_identified_by_their_names`: an identification
  that needs no other chart's data: in CIELAB under a 6504 K source the neutrals are achromatic with L* = 10 V of their
  Munsell value V within 3, the third row's six colours run red, yellow, green, cyan, blue, magenta round the hue
  circle, each other colour lies between the two its name names, plus four orderings (moderate red less chromatic than
  red, the skins, foliage, the three blues, blue sky nearer cyan than blue flower). `chart_swaps.py`: 276 of 276 swaps
  of two names caught; the review's sRGB identification still 24/24;
- the lamp lines' spot values (S2);
- `test_the_tables_are_the_checked_ones`: the sha256 of each literal table as checked against its source, so that a
  changed table cannot pass without the record's checks being run again and its digest updated.
- `soda_lime_rubin`'s `checked` now names `rubin_check.py` for the κ at every row against the scan (98 by script, 8 by
  reading) and the test file for the spot values (RU updated).

Verified, the mutants (`out/mutants_after.txt`): of the review's 21 mutants that change something
(its 22nd is a control), killed with the digest test **20 of 21**, without it **19 of 21** (the review's run: 9 of 21); survivors: `pol_k2`
(k₂ by the cancelling root: equal to round-off, as the review expected), and without the digest `chart_value` (a
reflectance at 660 nm, between the spot wavelengths: only the digest pins every cell). The review's two other
survivors are killed by the two tests added for them: `below_limit` (no interval of the four sheets has a bound on its
right node only: the synthetic sheet) and `table_n_prec` (for BOROFLOAT 33 the leave-one-out estimate lies above the
node precision everywhere, so no output changed: the rule is pinned on the nodes). The response's own 14 mutants:
**14 of 14** with the digest, 13 of 14 without it (`chart_value_white` needs the digest).

### S5 (should-fix) the third sheet's 5.24 % explained wrongly — **fixed** [error in earlier]

The record §5 now: «With this sheet's small k₂ the result is set by k₁ (the k₂ term 0.064 points of 5.241 %); of the
+0.16-point difference from the design, k₂ accounts for +0.34 and k₁ for −0.17 (each changed alone from the design's
values; with the design's k₂ the k₂ term was 0.435 points, 8.6 % of the result)», with the first version's sentence
named as an error. The builder's texts for STATUS and the design note (final.md) carry the same correction.

Verified: `out/third_sheet.txt`: real sheet s³ 5.305 %, k₂ term 0.064 %, T 5.241 %; design 5.513 − 0.435 = 5.079 %;
k₂ alone +0.343, k₁ alone −0.172 (from the real sheet back: +0.334, −0.181); total +0.162. The test of the three-sheet
formula (`test_malus_with_real_sheets_against_the_closed_form`) is unchanged.

### S6 (should-fix) «in air» attributed to the filter sheets — **fixed** [error in earlier]

The module's docstring: «in air for the lamp lines (the Handbook says so); SCHOTT's filter sheets, Knight Optical's
polariser sheet and Liu et al.'s data do not say whether theirs are in air or in vacuum (the difference, about 0.15
nm at 550 nm, lies far below the filters' edge tolerance of ±6 nm and the 1 nm and 10 nm steps of the tables)»; the
record §3 says the same. Verified: the texts of the SCHOTT collection, Knight's sheet and Liu et al.'s paper contain no
«vacuum» or «air wavelength» (searched); the review's 0.15 nm checked (n_air − 1 ≈ 2.8·10⁻⁴ at 550 nm).

### N1 the comment «1.00 «4.379x10-6»» — **fixed** [error in earlier]

The comment is gone; the scan's «4.591x1o-6» at 1.00 µm is now one of the tested spot values (and 0.40 µm's 2.047·10⁻⁷
is tested with a note that the text layer garbles it).

### N2 the «uncertainty below 0.001 Å» clause — **fixed**

`lamp_lines_nist`'s `validity` rewritten (S2): the clause is gone; it states that each line's main component agrees
with the ASD within 1.5 pm (25 of 25).

### N3 the collection re-stamped «Version December 2026» — **fixed**

The module's docstring and the record §3: the copy read (June 2026, sha256 364ca8904400e334) and that the URL serves
re-stamped issues, the December one (sha256 d4da54e895261a9e) with the four sheets unchanged (the review's own check,
re-run on the processed module: `out/schott_filters_after.txt`).

### N4 an empty range's misleading message — **fixed**

`lamp_lines` refuses `lo_nm > hi_nm` with its own message «… the wavelength range … nm is empty (its lower end lies
above its upper end)» (a plain ValueError: not a range of the data); out-of-range ends keep `material.out_of_range`.
Test in `test_lamp_lines_api`; mutant `empty_range` killed. New msgid with RU.

### N5 the shared documents not updated in the snapshot — **handed to the integrator's merge**

`lfphys/README.md`, `lfphys/LAYERS.md`, `STATUS.md`, `lfphys/PLAN.md` and the design's note are merged by the
integrator for all of AB4-b's steps (the brief). Their texts, updated by S1–S6, are in the step's final notes (the
processing's `final.md`), each with the changed parts marked.

### N6 `filter_below_limit` with d = 0 — **fixed**

`filter_below_limit(name, lam_nm, d_mm=None)`: False where d_mm = 0 (τᵢ = 1 exactly), the same refusal of a negative
d as `filter_internal_transmittance`. Tested; mutant `below_limit_d0` killed.

### N7 licence facts for SCHOTT, Knight Optical, LD Didactic, BabelColor, CIE — **rejected (no change)**

The review asks for no change. Reason: the engine takes numbers (facts) from SCHOTT's and Knight's sheets as it did for
SCHOTT's optical glasses before, the record §1 says so; BabelColor's spectra are not reproduced (the identification
file carries RMS distances only, and the new test needs no BabelColor data); the CIE's CC BY-SA tables stay outside
the repository. The review's note on a substantial extraction of SCHOTT's database (many glasses) is consistent with
taking four sheets for the benches; nothing to change now.

## Files changed by this processing (repository paths)

- `lfphys/lfphys/core/data_optics.py` (S1–S4, S6, N2–N4, N6), `lfphys/lfphys/core/data.py` (`soda_lime_rubin`'s
  `checked`), `lfphys/lfphys/locales/ru.json` (−7 msgids of E-DATA, +9), `lfphys/tests/test_optics_data.py`;
- `NOTICE`, `lfphys/NOTICE` (S3);
- `lfphys/sources/optics_data_2026-12-21.md` (§1, §3, §5, §7, §8, §9), `lfphys/sources/optics_data_2026-12-21/`
  {`parse_schott_filters.py`, `make_literals.py`, `lines_vs_asd.py`, `lines_vs_asd.txt`};
- this folder: `RESPONSE.md`, `response_checks/`; `../README.md` (the registry row).
