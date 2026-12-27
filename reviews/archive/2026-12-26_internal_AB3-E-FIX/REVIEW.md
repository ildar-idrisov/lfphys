# Review AB3-E-FIX: four older problems before AB3's worlds

**Status: awaiting processing.**

- **Reviewer:** internal (Claude subagent, R-FX). I wrote none of the code under review.
- **Date:** 2026-12-26.
- **Under review:** the difference between `ab3/fx/base` and `ab3/fx/snap` (29 files changed or added; `review/out/reviewed_files.sha256`), and `ab3/fx/final.md`, read as claims to check.
- **Not reviewed:** older code; the texts for `STATUS.md`, `PLAN.md`, `LAYERS.md`, `README.md` only where a finding touches them.
- **Environment:** CPU only, at most two containers at a time, 2 CPUs and 3–4 GB each (`ab3/run.sh`; `lfphys-viz`, `node:24`, Playwright v1.58.2).
  The mutant tree was a copy, deleted afterwards.
- **Scripts and outputs:** `ab3/fx/review/scripts/`, `ab3/fx/review/out/` (the brief's place for them).

## Summary

| severity | count | ids |
|---|---|---|
| error | 1 | F-1 |
| should-fix | 1 | F-2 |
| nit | 4 | F-3 … F-6 |

Items 2 and 4 do what they say. Item 1 fixes the real instances, but its test sees only the literal form. Item 3 is not closed: on metal gratings
that are not in the step's own set, `converged: True` comes back with errors up to 1.2e-2.

## Findings

### F-1 [error] The default window says `converged: True` with errors up to 6 times its tolerance (metals, p light)

`lfphys/lfphys/core/optics/gratings.py`, `_widened`, `MARGIN_CHECK`; the validity text; `sources/gratings_2026-12-22.md` §4.8; the README and
STATUS texts in `final.md`.

I solved 185 lamellar gratings in p light, chosen at random: Al, Ag, Au, Cu, Cr by round indices, 0.63–1.55 µm, fills 0.09–0.96, periods 0.6–4 λ,
depths 0.05–1 λ, on glass or on the metal (`survey.py`). The reference is an explicit window of ±300 orders.

| set | cases | converged | of these, error > 2e-3 | error above the estimate (error > 1e-4) |
|---|---|---|---|---|
| fills k/11 | 45 | 43 | 3 | 5 |
| Ag and Au, random fills | 45 | 42 | 7 | 9 |
| narrow slits (Ag, Au) | 35 | 31 | 3 | 5 |
| all metals, random fills | 60 | 57 | 3 | 7 |
| **together** | **185** | **173** | **16** | **26** |

All 16 stay above 2e-3 against ±400 orders, and the explicit values settle there (`ladder_*.txt`). The worst ones:

| grating (θ in rad) | tried | estimate | error |
|---|---|---|---|
| Ag 0.14+11.4i, λ 1.55, fill 0.4837, d 1.7012, h 1.1059, θ 0.2628, on Ag: R₋₁ 0.96061, ±400: 0.97239 | first window only (42 orders) | 1.4e-3 | **1.18e-2** (8.4 ×) |
| Cu 0.25+3.4i, λ 0.65, fill 7/11, d 0.4649, h 0.1478, θ 0, on Cu: R₀ 0.84116, ±400: 0.84702 | first window only (41) | 2.0e-3 | 5.9e-3 (3.0 ×) |
| Au 0.18+3.4i, λ 0.63, fill 0.7296, d 2.0700, h 0.0639, θ 0, on glass: R₀ 0.53371, ±400: 0.53931 | two windows (75) | 1.4e-3 | 5.6e-3 (3.9 ×) |
| Cu, λ 0.65, fill 0.1474, d 1.9908, h 0.5316, θ 0, on glass: T₀ 0.55055, ±400: 0.54760 | first window only (49) | 5.9e-4 | 3.0e-3 (5.0 ×) |

In the first row the result is the old default's own, with an error larger than the 9.9e-3 that opened V59 (ba), and it is now marked as converged.

**Why.** In 9 of the 16 cases the first try is accepted on one comparison, +20 against +9 orders. The docstring's argument («the other parity») is
the one for a fill of 1/2. For a fill f the swing goes as sin(πfm), so two windows 11 orders apart agree by accident when 11 f is near a whole
number. Several of the cases have such fills (7/11, 8/11, 0.2711, 0.7296); others (0.4837, 0.1474) are accidents of another kind. That explanation
is my reading, not a proof. The step's 131 cases have the fills 0.5, 0.3, 0.62 and 0.37 only, so «at most 9.2e-4 in p light, at most 1.03 times the
estimate» describes that set and not the method.

**Fix, tried** (`trial.py`, `trial_*.txt`): compare the first try with two narrower windows, +9 and +14 (differences 11 and 6, no common factor), and
every later one with the three before.

| rule, on the same 185 cases | converged with error > 2e-3 | largest such error | unconverged | CPU |
|---|---|---|---|---|
| as built | 16 | 1.2e-2 | 12 | 79 s |
| +9 and +14, three back | 3 | 2.9e-3 | 20 | 101 s |

A factor on the estimate in p light for a complex index would take the rest. Whatever is chosen: measure it on fills over the whole range, put the
first two rows above into `test_gratings.py`, and correct the docstring, §4.8 and the texts for STATUS and README.

### F-2 [should-fix] The static test finds only the literal `t("T")`; the same mistake through a loop, a table or a helper passes

`visualizations/tests/i18n_tools.py`, `lone_units_js`, `unit_labels_py`; `tests/test_i18n.py`.

On a copy I wrote S04's tension as `for (const [s, q] of [["T", tv]]) label(g, t(s), …)` and added `rows.push(["N", q, COLORS.q])` to S03's energy
bars, whose existing code draws each row's name with `t(name)`. The page would show «Тл» and «Н». The whole static part of `test_i18n.py` passes: 94 passed (`mut_i18n.txt`).
This is the form of the step's own second instance (`orbitview.js`), which is guarded only by three pinned lines, and the likely one for S30's arrows
(F, N, T in one list).

`symbols.py` lists more that is silent (`symbols.txt`):
- JavaScript: `["T", "N"].map(t)`, a constant, a table of names, `rows.push([1, t("T")])`, `` `${i + 1} ${t("T")}` ``, `t` imported under another name;
- Python: a unit's msgid under `name`, `short`, `text`, `ylabel`, `names`, `coord_names`, in a legend's tuple, as a check's positional label.

In the other direction, a unit in brackets or after a comma (`` `F (${t("N")})` ``, `"F, " + t("N")`) is reported and needs the marker; no such line
exists today.

**Fix:** in a file that calls `t(<a variable>)`, report also a plain string literal equal to a unit's msgid that stands first in an array's row, in a
list or as a table's value, unless marked; add `name`, `short`, `text` and the axis labels to `_LABEL_KEYS`. Or say in the test's docstring and
in `RULES.md` §7 that only the literal form is found.

### F-3 [nit] «Up to 401 orders» is not where the widening ends

`gratings.py`, `_widened` (`step < N / 10`), the validity text, §4.8. The last step is refused when it would add less than a fifth, so an unconverged
result may hold from about 335 orders. Granet's grating with `tol=3e-4` stops at 336 orders with the estimate 3.6e-4, although 400 were allowed
(`misc.txt`); in the survey unconverged results came with 336, 337, 343, 386 and 401 orders. Either take the last step to the cap, or say «about 335 to 401».

### F-4 [nit] `plotPainted` accepts a plot painted seconds late

`visualizations/tests/browser/demo_screens.mjs`. With the helper's own text on a small page (`late.mjs`, `late.txt`) a plot painted 1, 5 and 9 s after the click passes the check;
one never painted fails, and so does a ground painted without its curves. The code paints in the next frame, and the step measured a
wait of one frame at most, so a late plot is a defect that this wait lets through (its `frames` stand in the log only). **Fix:** `ink.frames <= 3`
in the check: a count of frames does not depend on how slow the page is.

### F-5 [nit] Three unknown or doubtful poses are still drawn without a word

`visualizations/player/js/schematic.js`, `bodyGeometry` (`frames.txt`, `sheaves.txt`):
- the frame's whole `bodies` null: everything at rest, nothing said (`bodies ? … : undefined`; also `state.bodies || {}` and the views' `frame.bodies || {}`), while one body's null state is refused;
- a pulley's list `phi: [0.1, 0.2]` with `phi_deg` beside it is drawn (the degrees are refused only with a single number), and a list shorter or longer than the sheaves too;
- a pose that the kind does not read (`d: null` of a lever) is passed over; open item 3 names this for hosted bodies only.

No world sends any of these.

### F-6 [nit] An unwrapped comment

`visualizations/s38_wave_optics/engine/optics.py`, the comment on the aluminium lines' window: one line of about 230 characters, the next a leftover half line.

## Confirmed

- **Explicit windows bit for bit.** 120 random structures (lamellar, sinusoid, uniform, two layers; s and p; both rules; M and (lo, hi); with and
  without `estimate`; Rayleigh anomalies among them): every key and array of the result identical in base and snapshot (`explicit_bits.txt`).
- **s light.** 40 random metal gratings: all converged, no error above its estimate or the tolerance (`random_s.txt`).
- **Laurent's rule** by default is not passed off as converged on the metals tried: all four end unconverged (`misc.txt`).
- **Cost.** Metals in p light take up to 5 s of CPU in the survey; a 125 µm glass relief 7.7 s against 4.8 s for its one window.
- **S38.** Its aluminium lines pass explicit windows, so F-1 does not touch them; its reliefs are dielectric. The step's comparison (`conv/s38_cmp.txt`)
  agrees with its text (read, not run again).
- **Valid frames.** S08 and S31 at 80 random settings off the site's grid (24 refused by the worlds themselves): 56 benches, 448 frames, 1344 values
  in `bodies`, none null or not finite. 768 drawings by the old and the new `schematic.js`: geometry, items and problems identical (`frames.txt`).
- **Not known on purpose.** A dynamometer's `F` null is drawn; a null `theta`, `axis_rad`, `s`, `z` and an angle in degrees are refused with the body's name.
- **The wait in `demo_screens.mjs`** counts the colours in the frame it accepts, and a missing or blank plot fails. That no world's key holds the script is read from the step's output, not run again.
- **Tests on the snapshot:** `test_gratings.py` 50 passed; the player's Node suite 164 of 164.
