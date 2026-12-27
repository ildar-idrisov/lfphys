// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The framework's additions of batch EX2b (design lfphys/sources/explore_EX2b_2026-11-27_design.md §7), step F3:
//  - F3-1: the Explore screens fold into one select below 1000 px when a world has two Explore screens or more, and at
//    1000 px or more only when the bar measured with their tabs does not keep its one line (the owner, 2026-12-05:
//    tabs on a wide screen while they fit; before, more than five tabs folded at any width) (explore.js foldsExplore,
//    barPlan, foldText);
//  - F3-2: a measurable declared with "log10": true holds the base-10 logarithm of its quantity and is written «10^−149.9»
//    (explore.js log10Text, measText, pointCsv): u37's p-values reach below the double's 10⁻³⁰⁸.
// The cases are computed by hand. Run from visualizations/: node --test player/js/tests/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { setCatalogue } from "../i18n.js";
import { barPlan, foldsExplore, foldSize, foldText, log10Text, measText, pointCsv } from "../explore.js";

const W = (k) => ({ id: `w${k}`, kind: "watch" }), E = (k, label) => ({ id: `e${k}`, kind: "explore", label: label || { $t: "Explore" } });
const L = (k) => ({ id: `l${k}`, kind: "lab" });

test("F3-1: the Explore screens fold into a select below 1000 px with two or more; the number of tabs does not fold", () => {
  // u35 after EX2b: Watch, Boundary, Coatings, Polarisation, Beam shifts, Lab work: six tabs (folded at any width
  // before 2026-12-05; now tabs on a wide screen while they fit, the owner's choice)
  const u35 = [W(1), E(1), E(2), E(3), E(4), L(1)];
  assert.equal(foldsExplore(u35, 1280), false);
  assert.equal(foldsExplore(u35, 2560), false);
  assert.equal(foldsExplore(u35, 1000), false, "1000 px is not below 1000 px");
  assert.equal(foldsExplore(u35, 999), true);
  assert.equal(foldsExplore(u35, 390), true);
  // u34 after EX2b: Watch, Explore, «Spinning hole», «Inspiral», Lab work
  const u34 = [W(1), E(1), E(2), E(3), L(1)];
  assert.equal(foldsExplore(u34, 1280), false);
  assert.equal(foldsExplore(u34, 999), true);
  // the toy s98: Watch, Explore, «Throws», Lab work
  assert.equal(foldsExplore([W(1), E(1), E(2), L(1)], 1280), false);
  assert.equal(foldsExplore([W(1), E(1), E(2), L(1)], 390), true);
  // a world of many tabs: still tabs at 1000 px or more by the rule (the measurement decides)
  assert.equal(foldsExplore([W(1), E(1), E(2), E(3), E(4), E(5), E(6), L(1), L(2)], 1920), false);
  // one Explore screen never folds (nothing to choose), whatever the number of tabs or the width
  assert.equal(foldsExplore([W(1), E(1), L(1)], 390), false);
  assert.equal(foldsExplore([W(1), W(2), W(3), E(1), L(1), L(2)], 1280), false);
  assert.equal(foldsExplore([], 390), false);
  assert.equal(foldsExplore(null, 390), false);
});

test("I-F: the Explore screens fold also when the bar measured with their tabs does not keep its one line", () => {
  const u34 = [W(1), E(1), E(2), E(3), L(1)], u35 = [W(1), E(1), E(2), E(3), E(4), L(1)];
  assert.equal(foldsExplore(u34, 1280, true), true, "u34's five tabs in Russian at 1280 px with their full names");
  assert.equal(foldsExplore(u34, 1280, false), false);
  assert.equal(foldsExplore(u35, 1280, true), true);
  assert.equal(foldsExplore([W(1), E(1), L(1)], 1280, true), false, "one Explore screen: nothing to fold");
});

test("I-F, 2026-12-05: the top bar's plan is the fullest that keeps its one line: tabs, tabs with the theme and the help in the menu, the fold, then the buttons in the menu", () => {
  const u34 = [W(1), E(1), E(2), E(3), L(1)], u35 = [W(1), E(1), E(2), E(3), E(4), L(1)], one = [W(1), E(1), L(1)];
  const tried = [];
  const fitsWhen = (ok) => (p) => { tried.push({ fold: p.fold, compact: p.compact }); return ok(p); };
  // everything fits: the tabs, nothing measured (u35's six tabs too since 2026-12-05)
  assert.deepEqual(barPlan(u34, 1280, () => true), { fold: false, compact: 0, measured: false });
  assert.deepEqual(barPlan(u35, 1280, () => true), { fold: false, compact: 0, measured: false });
  // the tabs fit once the theme and the help are in the menu: they stay tabs
  tried.length = 0;
  assert.deepEqual(barPlan(u35, 1280, fitsWhen((p) => p.compact >= 1)), { fold: false, compact: 1, measured: false });
  assert.deepEqual(tried, [{ fold: false, compact: 0 }, { fold: false, compact: 1 }]);
  // u34 at 1280 px whose tabs do not fit even so: folded by the measurement, the buttons back on the bar
  tried.length = 0;
  assert.deepEqual(barPlan(u34, 1280, fitsWhen((p) => p.fold)), { fold: true, compact: 0, measured: true });
  assert.deepEqual(tried, [{ fold: false, compact: 0 }, { fold: false, compact: 1 }, { fold: true, compact: 0 }]);
  // folded and still too wide (W35b: u35 in Russian at 1280 px, 4 px): the theme and the help into the menu
  tried.length = 0;
  assert.deepEqual(barPlan(u35, 1280, fitsWhen((p) => p.fold && p.compact >= 1)), { fold: true, compact: 1, measured: true });
  assert.deepEqual(tried, [{ fold: false, compact: 0 }, { fold: false, compact: 1 }, { fold: true, compact: 0 }, { fold: true, compact: 1 }]);
  // the tabs are never kept at the price of «How we know this is right» leaving the bar: no plan { fold: false, compact: 2 }
  tried.length = 0;
  assert.deepEqual(barPlan(u35, 1280, fitsWhen(() => false)), { fold: true, compact: 2, measured: true });
  assert.ok(!tried.some((p) => !p.fold && p.compact === 2), JSON.stringify(tried));
  // one Explore screen: no fold to try, straight to the menu; nothing fits: the last plan; no plan tried twice
  tried.length = 0;
  assert.deepEqual(barPlan(one, 1280, fitsWhen((p) => p.compact === 2)), { fold: false, compact: 2, measured: false });
  assert.deepEqual(tried, [{ fold: false, compact: 0 }, { fold: false, compact: 1 }, { fold: false, compact: 2 }]);
  assert.deepEqual(barPlan(one, 1280, () => false), { fold: false, compact: 2, measured: false });
  // below 1000 px the rule folds: the fold is tried first, never the tabs
  tried.length = 0;
  assert.deepEqual(barPlan(u34, 390, fitsWhen(() => false)), { fold: true, compact: 2, measured: false }, "below 1000 px the rule folds");
  assert.deepEqual(tried, [{ fold: true, compact: 0 }, { fold: true, compact: 1 }, { fold: true, compact: 2 }]);
});

test("F3-1: an option of the select names its screen: «Explore: Boundary», the default label «Explore» alone", () => {
  setCatalogue("en", {});
  assert.equal(foldText(E(1, { $t: "Boundary" })), "Explore: Boundary");
  assert.equal(foldText(E(1)), "Explore", "a screen without a label of its own: not «Explore: Explore»");
  assert.equal(foldText(E(1, "Beam shifts")), "Explore: Beam shifts");
  // below 1000 px (a third of a phone's bar): the screen's own label alone, so that «Explore: …» does not cut it off
  assert.equal(foldText(E(1, { $t: "Boundary" }), true), "Boundary");
  assert.equal(foldText(E(1), true), "Explore");
  setCatalogue("ru", { "Explore: {screen}": "Исследование: {screen}", Explore: "Исследование", Boundary: "Граница" });  // i18n-ok: a catalogue under test
  assert.equal(foldText(E(1, { $t: "Boundary" })), "Исследование: Граница");  // i18n-ok
  assert.equal(foldText(E(1)), "Исследование");  // i18n-ok
  assert.equal(foldText(E(1, { $t: "Boundary" }), true), "Граница");  // i18n-ok
  setCatalogue("en", {});
});

test("AB3 S30 (s6): a name longer than the select's room is set smaller until it fits, never under 12 px", () => {
  assert.equal(foldSize(81, 149, 14), 14);   // «◎ Резонанс»: fits
  assert.equal(foldSize(149, 149, 14), 14);
  const px = foldSize(169, 149, 14);         // «◎ Свободные колебания» at 390 px
  assert.equal(px, 12.3); assert.ok((169 * px) / 14 <= 149);
  assert.equal(foldSize(300, 149, 14), 12);  // the ellipsis stays
  assert.equal(foldSize(100, 0, 14), 14);    // not laid out yet
});

test("F3-2: a logarithm's readout is written «10^−149.9», in the language's decimal sign, with no group separator", () => {
  setCatalogue("en", {});
  assert.equal(log10Text(-149.87), "10^−149.9", "four significant digits of the logarithm, as a readout's value");
  assert.equal(log10Text(-149.87, 5), "10^−149.87");
  assert.equal(log10Text(-1.5229), "10^−1.523");
  assert.equal(log10Text(-0.30103), "10^−0.3010");
  assert.equal(log10Text(-1523.44), "10^−1523", "no thousands separator in an exponent (fmt would write «1,523»)");
  assert.equal(log10Text(-12345.6), "10^−12346");
  assert.equal(log10Text(0), "10^0.000");
  assert.equal(log10Text(2.5), "10^2.500");
  assert.equal(log10Text(-0.00001), "10^−0.00001000", "a value near 0: four significant digits too");
  assert.equal(log10Text(-1e-12), "10^0.00000000", "a logarithm that rounds to 0 (at most 8 decimals, as readoutText) has no minus sign");
  assert.equal(log10Text(null), "—");
  assert.equal(log10Text(Number.NEGATIVE_INFINITY), "—", "−∞ (p = 0 exactly) is not a readout: the world sends null");
  setCatalogue("ru", {});
  assert.equal(log10Text(-149.87), "10^−149,9");
  assert.equal(log10Text(-1523.44), "10^−1523");
  setCatalogue("en", {});
});

test("F3-2: measText writes a log10 measurable as a power of ten, its reference too; never as a count", () => {
  setCatalogue("en", {});
  const p = { id: "p_binom", label: "p (binomial)", unit: "", log10: true };
  assert.deepEqual(measText(p, { p_binom: -149.874 }), { value: "10^−149.9", ref: null });
  // a whole logarithm is not a count («−150» would read as a number of events)
  assert.deepEqual(measText(p, { p_binom: -150 }), { value: "10^−150.0", ref: null });
  assert.deepEqual(measText(p, { p_binom: null }), { value: null, ref: null }, "not reached");
  const pr = { id: "p_binom", label: "p", log10: true, ref: "p_pub", ref_label: "published" };
  assert.deepEqual(measText(pr, { p_binom: -9.8836, p_pub: -8.2291 }), { value: "10^−9.8836", ref: "(published 10^−8.2291)" },
    "with a reference both to 5 significant digits, as a plain readout's");
  // the same values without the flag stay what they were
  assert.deepEqual(measText({ id: "x", unit: "" }, { x: -150 }), { value: "−150", ref: null });
});

test("F3-2: «CSV of this point» names a log10 column «log₁₀ …» and keeps the logarithm (a spreadsheet cannot hold 10⁻⁴⁰⁰)", () => {
  const Wd = { frames: [{ t: 0, meta: { meas: { p: null, n: 0 } } }, { t: 1, meta: { meas: { p: -412.25, n: 7 } } }] };
  const ms = [{ id: "p", label: "p (binomial)", log10: true }, { id: "n", label: "trials" }];
  assert.equal(pointCsv(Wd, 1, ms, (m) => m.label), "\"t, s\",log₁₀ p (binomial),trials\n0,,0\n1,-412.25,7\n");
  assert.equal(pointCsv(Wd, 1, ms, (m) => m.label, "t, s", { sep: ";", dec: "," }), "t, s;log₁₀ p (binomial);trials\n0;;0\n1;-412,25;7\n");
});
