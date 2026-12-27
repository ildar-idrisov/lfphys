# Acrylic and a plastic optical fibre: sources and checks — 2026-12-26 (AB3, step E-OPT)

The record behind two entries of `core.data`: `pmma_beadie2015` (the refractive index of acrylic glass; served by
`core.optics.materials`, form `power_n2`) and `fibre_ck40` / `FIBRE_CK40` (a plastic optical fibre's data sheet; used by
`core.optics.light_guide.fibre_ck40`). The design that asks for them: `explore_AB3_2026-12-25_design.md` §S35.3, §S35.4,
§S35.9. Status codes as in `materials_2026-11-18.md`: CHECKED / TRANSCRIPTION / DIFFERS. Files were downloaded on
2026-12-25 and 2026-12-26 with a generic client name and no personal identifier in any request, into notes outside the
repository; sha256 prefixes (16 hex digits) identify them.

## 1. Acrylic: Beadie et al. 2015 — TRANSCRIPTION

- **Source**: G. Beadie, M. Brindza, R. A. Flynn, A. Rosenberg, J. S. Shirk, «Refractive index measurements of poly(methyl
  methacrylate) (PMMA) from 0.4-1.6 μm», Appl. Opt. 54, F139–F143 (2015), doi 10.1364/AO.54.00F139. The paper was not
  read (behind a paywall): the numbers are those of the refractiveindex.info database.
- **File**: refractiveindex.info-database, `database/data/organic/(C5H8O2)n - poly(methyl methacrylate)/nk/Beadie.yml`,
  sha256 b7175841d460e8b9 (downloaded twice, 2026-12-25 and 2026-12-26: the same file). It prints «wavelength_range: 0.42
  1.62», «coefficients: 2.1778 6.1209e-3 2 -1.5004e-3 4 2.3678e-2 -2 -4.2137e-3 -4 7.3417e-4 -6 -4.5042e-5 -8» («formula
  3»: n² = c₀ + Σ cᵢ λ^pᵢ, λ in µm), «temperature: 293.25», «20.1 °C. Absolute accuracy < 2×10⁻⁴.»
- **Licence**: «refractiveindex.info database is in the public domain», «copyright and related rights waived via CC0 1.0»
  (the file's head; the database's `LICENSE`, sha256 36ffd9dc085d529a, the same file as in 2026-11-18 and 2026-12-21).
- **Not in it**: an absorption (κ = 0 in the engine: every transmission is an upper bound); whether λ and n refer to air
  or to a vacuum (2.7·10⁻⁴ of n, the size of the stated accuracy).

| check | printed | this formula | difference |
|---|---|---|---|
| PASCO OS-8515C, manual (33fdc825269d2c28), «1.497 for light of», «wavelength 486 nm in a vacuum (blue light), 1.491 for wavelength 589 nm (yellow)» | 1.497 (486 nm) | 1.4984 | +0.0014 |
| the same | 1.491 (589 nm) | 1.4925 | +0.0015 |
| the same | 1.489 (651 nm) | 1.4902 | +0.0012 |
| LD Didactic 459 45, «Refractive index: 1.49» (no wavelength) | 1.49 | 1.4925 (589 nm), 1.4907 (635 nm) | +0.0025, +0.0007 |

**Other samples** in the same database, n at 589 nm: Sultanova et al. 2009 (7ab2a92e75476c29) 1.4906, Szczurowski 2013
(84dfdc6a162d0d86) 1.4905, Zhang et al. 2020, two makers' sheets, 1.4928 (df9b6d00e9fb685a) and 1.4851
(334f57016d16170e); Tsuda et al. 2018, a baked resist film (cc65fbf3e23e7119), 1.4868 at 600 nm, the end of its range.
So "acrylic" is known to about 0.008 in n, 0.27° in the critical angle against air: a school body's own index is its
own. Which sample a maker's body is close to is not known.

**Absorption of other samples**: Zhang et al.'s two tables give κ = 1.15·10⁻⁷ to 2.76·10⁻⁷ between 420 and 700 nm: over 100 mm
and between 600 and 700 nm 56 to 81 % of the light would pass. Not used: whether it holds for a cast school bar is not
known; the worlds state the upper bound.

**The formula's own numbers** (tests: `test_optics_data.py`): critical angles against n = 1 at the lines g, d, 635 nm, C:
41.705°, 42.067°, 42.129°, 42.153°; the group index at 650 nm 1.5106; dn/dλ at 550 nm −5.1898·10⁻⁵ per nm (against the
complex step to 10⁻¹¹).

## 2. The plastic fibre: Mitsubishi Eska CK-40 — CHECKED

- **Source**: Mitsubishi Chemical Corporation, «Data Sheet Apr,3 2019», «CK-40» (PDF, sha256 c5d96953112d22c9). Product data:
  the engine records printed facts, not the document. The sheet says «The specifications is subject to change without
  notice.» and «The information contained herein is presented as guide for the product selection.»

| row as printed | min. / typ. / max. | `FIBRE_CK40` |
|---|---|---|
| «Core Material» «Polymethyl-Methacrylate Resin», «Cladding Material» «Fluorinated Polymer» | | in the text |
| «Core Refractive Index» | 1.49 | `core_index` |
| «Refractive Index Profile» | «Step Index» | in the text |
| «Numerical Aperture» | 0.5 | `na` |
| «Core Diameter» µm | 920 / 980 / 1,040 | `core_diameter_um` |
| «Cladding Diameter» µm | 940 / 1,000 / 1,060 | `cladding_diameter_um` |
| «Transmission Loss», «[ 650nm Collimated Light ]», «[ 10m-1m cutback ]», dB/km | – / – / 200 | `loss_db_per_km`, `loss_nm` |
| «Minimum Bend Radius», «Loss Increment ≦0.5dB», «[ A Quarter Bend ]», mm | 25 | `bend_radius_mm`, `bend_loss_db`, `bend_angle_deg` |
| «All tests are carried out under temperature of 25℃ unless otherwise specified.» | | `temperature_C` |

**What the engine adds, as stated assumptions** (`light_guide.fibre_ck40`): the cladding's index √(1.49² − 0.5²) = 1.4036; the
core's 1.49 taken at 650 nm, with the acrylic's dispersion of §1 (so the group index is 1.5104, not the acrylic's
1.5106); the loss at its printed limit in both media, at 650 nm only (another wavelength is refused unless the loss is
left out); the same numerical aperture at every wavelength.
