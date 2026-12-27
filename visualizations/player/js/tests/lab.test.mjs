// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The lab's readings and table (lab.js; design lfphys/sources/explore_2026-11-14_design.md §2.3): an instrument rounds
// a computed value to its division and carries its declared error; derived columns propagate the error to second order,
// σ_f² = f′²σ² + ½f″²σ⁴ (an error at a stationary point too: review EX1-screens F14); one row per set-up (integrator
// D5); the table kept with its atlas's key; the law of a plot by its (x, y, model) (D4);
// the CSV carries the errors; a value with its error is written to the error's two significant digits. The cases are
// computed by hand. Run from visualizations/: node --test player/js/tests/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { computedFor, csv, derived, fitLines, instrumentText, loadRows, noteBeside, placeRow, pm, reading, readingText, rowOf, setupKey, sig4, variantOf, withUnit } from "../lab.js";
import { fit, pValueText } from "../fit.js";

const close = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${msg}: ${a} vs ${b}`);
const tape = { division: 0.001, error: 0.0005 }, ruler = { division: 0.01, error: 0.005 }, prot = { division: 1, error: 0.5 };

test("an instrument rounds to its division and carries its error", () => {
  assert.deepEqual(reading(tape, 0.6774011), { v: 0.677, e: 0.0005 });
  assert.deepEqual(reading(tape, 0.67751), { v: 0.678, e: 0.0005 });
  assert.deepEqual(reading(ruler, 0.6), { v: 0.6, e: 0.005 });
  assert.deepEqual(reading(prot, 44.6), { v: 45, e: 0.5 });
  assert.deepEqual(reading({ division: 0.5 }, 1.26), { v: 1.5, e: 0.25 }, "default: half a division");
  assert.deepEqual(reading({ division: 0.01, error: 0.2 }, 0.4517), { v: 0.45, e: 0.2 }, "a stopwatch: the reaction's error");
  assert.equal(reading(tape, null), null, "nothing to read");
  assert.deepEqual(reading(tape, -0.0001), { v: 0, e: 0.0005 }, "no negative zero");
});

test("derived columns and their errors σ_f² = f′²σ² + ½f″²σ⁴", () => {
  const two = (d1, d2, s) => Math.sqrt((d1 * s) ** 2 + 0.5 * (d2 * s * s) ** 2);
  const r = { v: 0.64, e: 0.005 };
  close(derived("sqrt", r).v, 0.8, 1e-15, "√"); close(derived("sqrt", r).e, two(1 / 1.6, -1 / (4 * 0.512), 0.005), 1e-15, "σ√");
  close(derived("square", r).v, 0.4096, 1e-15, "x²"); close(derived("square", r).e, two(2 * 0.64, 2, 0.005), 1e-15, "σx²");
  const th = { v: 30, e: 0.5 }, rad = Math.PI / 180;
  close(derived("sin2", th).v, Math.sin(Math.PI / 3), 1e-15, "sin 2θ");
  close(derived("sin2", th).e, two(2 * Math.cos(Math.PI / 3) * rad, -4 * Math.sin(Math.PI / 3) * rad * rad, 0.5), 1e-15, "σ sin 2θ");
  // at the stationary point 45°: the first-order term is 0, the second gives √½·4·(π/180)²·0.25 ≈ 2.2·10⁻⁴
  close(derived("sin2", { v: 45, e: 0.5 }).e, Math.SQRT1_2 * 4 * rad * rad * 0.25, 1e-12, "σ sin 2θ at 45°");
  assert.ok(derived("sin2", { v: 45, e: 0.5 }).e > 1e-4, "never ± 0 at the maximum (F14)");
  close(derived("inverse", { v: 2, e: 0.1 }).e, two(-1 / 4, 2 / 8, 0.1), 1e-15, "σ 1/x");
  close(derived("log", { v: 2, e: 0.1 }).e, two(0.5, -0.25, 0.1), 1e-15, "σ ln x");
  assert.equal(derived("sqrt", null), null);
  assert.equal(derived("sqrt", { v: -1, e: 0 }), null, "no value where the operation has none");
});

test("a row of the step's columns from the readings; the CSV with the errors", () => {
  const cols = [{ id: "h", label: "h, m", from: "ruler" }, { id: "L", label: "L, m", from: "tape" }, { id: "sqrt_h", label: "√h", of: "h", op: "sqrt" }];
  const cols1 = rowOf(cols, { ruler: { v: 0.64, e: 0.005 }, tape: { v: 0.542, e: 0.0005 } });
  assert.deepEqual(cols1.h, { v: 0.64, e: 0.005 });
  close(cols1.sqrt_h.v, 0.8, 1e-15, "√h");
  const text = csv(cols, [{ cols: cols1 }], (c) => c.label);
  const [head, line] = text.trim().split("\n");
  assert.equal(head, '"h, m","σ h, m","L, m","σ L, m",√h,σ √h');
  assert.equal(line.split(",").length, 6);
  assert.equal(line.split(",")[2], "0.542");
});

test("a value with its error", () => {
  assert.equal(pm(0.67738, 0.0042), "0.6774 ± 0.0042");
  assert.equal(pm(45.12, 0.5), "45.12 ± 0.50");
  // an exact value (error 0): four significant digits with their zeros, no «± 0» (V52 (y))
  assert.equal(pm(2, 0), "2.000");
  assert.equal(pm(1, 0), "1.000");
  assert.equal(pm(Math.sqrt(0.2), 0), "0.4472");
  assert.equal(sig4(9.99996), "10.00", "rounded before its decimals are chosen");
  assert.equal(sig4(12.3449), "12.34");
  assert.equal(sig4(0), "0.000");
});

test("a reading to the decimals of its division or its error; a unit after a value", () => {
  assert.equal(readingText({ division: 0.01, error: 0.005 }, { v: 0.6, e: 0.005 }), "0.600 ± 0.005", "F14");
  assert.equal(readingText({ division: 0.001, error: 0.0005 }, { v: 0.524, e: 0.0005 }), "0.5240 ± 0.0005");
  assert.equal(readingText({ division: 1, error: 0.5 }, { v: 45, e: 0.5 }), "45.0 ± 0.5");
  // an exact reading: its division's decimals, no «± 0» (V52 (y)); the instrument says why instead of «error ±0»
  assert.equal(readingText({ division: 0.01, error: 0 }, { v: 0.2, e: 0 }), "0.20");
  assert.equal(readingText({ division: 0.01, error: 0 }, { v: 1, e: 0 }), "1.00");
  const stand = instrumentText({ division: 0.01, error: 0, unit: "m", error_note: "the stand sets the chute's height at its marks" });
  assert.equal(stand, "division 0.01\u00a0m; exact: the stand sets the chute's height at its marks");
  assert.ok(!stand.includes("±"));
  assert.equal(instrumentText({ division: 0.01, error: 0, unit: "m" }), "division 0.01\u00a0m; exact");
  assert.equal(instrumentText({ division: 0.001, error: 0.0005, unit: "m" }), "division 0.001\u00a0m, error ±0.0005\u00a0m");
  // a sigma instrument: the run's own standard error, or an instrument's accuracy per reading named by its error_note
  assert.equal(instrumentText({ division: 0.0001, sigma: "u_err", unit: "V" }), "division 0.0001\u00a0V; error: the run's own standard error");
  assert.equal(instrumentText({ division: 0.0001, sigma: "u_err", unit: "V", error_note: "the manual's accuracy, ±(0.05 % + 1 count)" }),
    "division 0.0001\u00a0V; error: the manual's accuracy, ±(0.05 % + 1 count)");
  // the note beside the text (the step card and the task sheet) only where the text does not give it already (AB3 S35, P-6)
  for (const [i, beside] of [[{ division: 0.0001, sigma: "u_err", error_note: "why" }, false], [{ division: 0.01, error: 0, error_note: "why" }, false],
    [{ division: 0.01, error_note: "why" }, true], [{ division: 0.01, error: 0.02, error_note: "why" }, true], [{ division: 0.01 }, false]]) {
    assert.equal(noteBeside(i), beside);
    assert.equal((instrumentText({ unit: "V", ...i }).includes("why") ? 1 : 0) + (beside ? 1 : 0), i.error_note ? 1 : 0);
  }
  assert.equal(withUnit("41.9", "°"), "41.9°", "no space before the degree sign (F16)");
  assert.equal(withUnit("0.677", "m"), "0.677\u00a0m");
});

test("one row per set-up: a repeat replaces its row (integrator D5)", () => {
  const row = (h, L) => ({ values: { h_m: h }, cols: { L: { v: L, e: 0.0005 } } });
  let t1 = placeRow([], row(0.6, 0.524));
  assert.deepEqual([t1.n, t1.replaced, t1.rows.length], [1, false, 1]);
  t1 = placeRow(t1.rows, row(0.8, 0.605));
  t1 = placeRow(t1.rows, row(0.6, 0.524));
  assert.deepEqual([t1.n, t1.replaced, t1.rows.length], [1, true, 2], "the repeat replaced row 1");
  assert.equal(setupKey({ b: 1, a: 2 }), setupKey({ a: 2, b: 1 }), "the order of the controls does not matter");
  assert.notEqual(setupKey({ a: true }), setupKey({ a: 1 }));
});

test("the table is kept with its atlas's key: another key's rows are dropped (review EX1-screens F4)", () => {
  const store = new Map(), S = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), removeItem: (k) => store.delete(k) };
  S.setItem("k", JSON.stringify({ key: "aaa", rows: [{ values: {} }] }));
  assert.equal(loadRows(S, "k", "aaa").rows.length, 1);
  assert.deepEqual(loadRows(S, "k", "bbb"), { rows: [], dropped: 1 });
  assert.equal(store.has("k"), false);
  S.setItem("k", JSON.stringify([{ values: {} }, { values: {} }]));  // the format before the key: dropped
  assert.deepEqual(loadRows(S, "k", "aaa"), { rows: [], dropped: 2 });
});

test("«Computed for this bench»: the step's laws with the world's values, by id or <step>/<law> on a shared atlas (EX2 §5 F6 (d), F9)", () => {
  const laws = [{ x: "sqrt_h", y: "L", model: "line0", quantity: "slope", label: "k = L / √h", unit: "m^(1/2)", reference: "k_horizontal" }];
  const refs = { k_horizontal: { value: 0.67737, unit: "m^(1/2)", label: "k = v₀·√(2/g)", how: "closed form" } };
  const out = computedFor({ id: "heights", laws }, refs, (id) => ({ sqrt_h: "√h", L: "L" }[id]));
  assert.equal(out.length, 1);
  assert.equal(out[0].text, "slope of L against √h: 0.67737\u00a0m^(1/2); k = v₀·√(2/g)");
  assert.equal(out[0].how, "closed form");
  assert.equal(computedFor({ id: "heights", laws }, {}).length, 0, "no reference: nothing listed");
  const shared = computedFor({ id: "throws", shared: true, laws }, { "throws/k_horizontal": refs.k_horizontal });
  assert.equal(shared.length, 1, "on an Explore screen's atlas the reference is <step>/<law>");
});

test("the fit's output: parameters with the declared σ, χ², dof, χ²/dof, p, the Birge ratio, the scaled σ on its own line; no verdict (EX2 §5 F6 (c))", () => {
  const x = [0, 1, 2, 3, 4], y = [1.0, 3.1, 4.9, 7.2, 8.8];
  const r = fit(x, y, null, x.map(() => 0.1), "line");
  const L = fitLines(r, "line", false);
  assert.equal(L.length, 3);
  assert.ok(L[0].startsWith("line: a = ") && L[0].includes(`b = ${pm(r.params.b, r.sigmaDeclared.b)}`), L[0]);
  assert.ok(/^χ² = .*, dof = 3, χ²\/dof = .*, p = .*, Birge ratio √\(χ²\/dof\) = /.test(L[1]), L[1]);
  assert.ok(L[2].startsWith("σ scaled by the Birge ratio: ") && L[2].includes(pm(r.params.b, r.sigmaScaled.b)), L[2]);
  assert.equal(fitLines(r, "line", true).length, 1, "at school the parameters with their errors only");
  const ok = fit([1, 2, 3], [2, 4, 6.01], null, [0.1, 0.1, 0.1], "line0");
  assert.equal(fitLines(ok, "line0", false).length, 2, "χ²/dof ≤ 1: no scaled line");
  const none = fit(x, y, null, null, "line");
  assert.equal(fitLines(none, "line", false)[1], "(no declared errors: the σ come from the scatter of the points)");
  assert.ok(!fitLines(r, "line", false).join(" ").match(/✓|✗|agree/), "no verdict");
});

test("the fit's p beyond the double's range: printed from ln p, never «p = 0» (EX2 §5 F11)", () => {
  // a straight line through a zigzag of ±500 with σ = 1: χ² ≈ 2.2·10⁶ on 7 degrees of freedom, p ≈ 10⁻⁴⁸²⁵³⁵ (0 as a double)
  const r = fit([0, 1, 2, 3, 4, 5, 6, 7, 8], [0, 1e3, 0, 1e3, 0, 1e3, 0, 1e3, 0], null, new Array(9).fill(1), "line");
  assert.ok(r.p === 0 && r.lnp < -1e5, `p ${r.p}, ln p ${r.lnp}`);
  const line = fitLines(r, "line", false)[1];
  assert.ok(line.includes(`, p = ${pValueText(r.lnp)}, `) && /, p = \d\.\d+·10⁻[⁰¹²³⁴⁵⁶⁷⁸⁹]+, /.test(line), line);
});

test("the teacher's variant: found by its id (EX2 §5 F8 (b))", () => {
  const ws = { variants: [{ id: "a", values: { s1: { h_m: 0.6 } } }] };
  assert.equal(variantOf(ws, "a").values.s1.h_m, 0.6);
  assert.equal(variantOf(ws, "b"), null);
  assert.equal(variantOf(ws, null), null);
});

test("a trace's short label, a moment with its zone, a readout with its trailing zeros (review EX1-screens F8, EX1-worlds F11, F17)", async () => {
  const { diffText, readoutText, when } = await import("../explore.js");
  const C = [{ param: "h_m", label: "Launch height", unit: "m" }, { param: "v0", label: "Launch speed", unit: "m/s" }, { param: "angle_deg", label: "Launch angle", unit: "°" }];
  assert.equal(diffText(C, { h_m: 10, v0: 10, angle_deg: 0 }, { h_m: 10, v0: 15, angle_deg: 0 }), "Launch speed 10 m/s", "only what differs");
  assert.equal(diffText(C, { h_m: 1, v0: 5, angle_deg: 30 }, { h_m: 1, v0: 5, angle_deg: 45 }), "Launch angle 30°", "no space before °");
  assert.equal(diffText(C, { h_m: 1, v0: 5, angle_deg: 30 }, { h_m: 1, v0: 5, angle_deg: 30 }), "", "the same set-up: no label");
  assert.equal(when("2026-11-17T15:16:08+00:00"), "2026-11-17 15:16:08 UTC");
  assert.equal(when("2026-11-17T15:16:08.123Z"), "2026-11-17 15:16:08 UTC");
  assert.equal(when("2026-11-17T18:16:08+03:00"), "2026-11-17 18:16:08 UTC+03:00");
  assert.equal(readoutText(23.9), "23.90"); assert.equal(readoutText(18.512), "18.51"); assert.equal(readoutText(0.50491), "0.5049");
  assert.equal(readoutText(1.153), "1.153"); assert.equal(readoutText(0), "0.000");
});

// --- EX2 (design lfphys/sources/explore_EX2_2026-11-18_design.md §5 F1, F3–F5, F7) --------------------------------------
test("a counter reads a whole count: √N with error \"poisson\", one count for N = 0, or its exact count (F4)", () => {
  const det = { kind: "counter", division: 1, error: "poisson" };
  assert.deepEqual(reading(det, 838), { v: 838, e: Math.sqrt(838) });
  assert.deepEqual(reading(det, 0), { v: 0, e: 1 }, "a count of 0 has the error of one count");
  assert.deepEqual(reading(det, 3.0000000001), { v: 3, e: Math.sqrt(3) }, "a whole count");
  assert.equal(reading(det, -1), null, "no negative count");
  assert.equal(reading(det, null), null);
  assert.deepEqual(reading({ kind: "counter", division: 1, error: 0 }, 11), { v: 11, e: 0 }, "an exact count");
  assert.deepEqual(reading({ kind: "counter", division: 1, error: 2 }, 11), { v: 11, e: 2 });
  assert.equal(readingText(det, { v: 838, e: Math.sqrt(838) }), "838 ± 29");
  assert.equal(readingText(det, { v: 0, e: 1 }), "0 ± 1");
  assert.equal(readingText({ kind: "counter", error: 0 }, { v: 11, e: 0 }), "11");
  assert.equal(instrumentText(det), "counts; error √N (a count of 0 has the error of one count)");
  assert.equal(instrumentText({ kind: "counter", error: 0 }), "counts; an exact count");
  assert.equal(instrumentText({ kind: "counter", error: 2 }), "counts; error ±2");
});

test("a readout with the run's own error: σ from the measurable it names, the division only the display (F4)", () => {
  const E1 = { kind: "readout", division: 0.0001, error: null, sigma: "E_ab_se", unit: "" };
  assert.deepEqual(reading(E1, 0.70712, 0.0111), { v: 0.7071, e: 0.0111 });
  assert.equal(reading(E1, 0.70712, null), null, "no error yet: nothing to measure");
  // the run's own σ to its two significant digits, the value to the same decimals (review R2-P F14)
  assert.equal(readingText(E1, { v: 0.7071, e: 0.0111 }), "0.707 ± 0.011");
  assert.equal(readingText(E1, { v: -0.0349, e: 0.0300 }), "−0.035 ± 0.030", "the error keeps its second digit");
  assert.equal(readingText({ kind: "readout", division: 1e-5, sigma: "x" }, { v: -0.07724, e: 0.0005 }), "−0.07724 ± 0.00050");
  assert.equal(instrumentText(E1), "division 0.0001; error: the run's own standard error");
});

test("formula columns: the value and the error propagated over the earlier columns; an undefined cell says why (F5)", () => {
  const cols = [{ id: "npp", label: "N++", from: "c_pp" }, { id: "nmm", label: "N--", from: "c_mm" }, { id: "npm", label: "N+-", from: "c_pm" },
    { id: "nmp", label: "N-+", from: "c_mp" }, { id: "E", label: "E", expr: "(npp + nmm - npm - nmp) / (npp + nmm + npm + nmp)" },
    { id: "r", label: "r", expr: "sqrt(E - 1)" }];
  const det = { kind: "counter", division: 1, error: "poisson" };
  const rd = { c_pp: reading(det, 400), c_mm: reading(det, 400), c_pm: reading(det, 100), c_mp: reading(det, 100) };
  const why = {};
  const row = rowOf(cols, rd, why);
  close(row.E.v, 0.6, 1e-15, "E");
  // σ_E² = Σᵢ (∂E/∂Nᵢ σᵢ)² + ½ΣᵢΣⱼ (∂²E/∂Nᵢ∂Nⱼ σᵢσⱼ)² (expr.js; the mixed terms since review R2-F F2), with P = N++ + N--
  // = 800, M = N+- + N-+ = 200, N = 1000: ∂E/∂N++ = 2M/N², ∂E/∂N+- = −2P/N²; ∂²E/∂N++² = ∂²E/∂N++∂N-- = −4M/N³,
  // ∂²E/∂N+-² = ∂²E/∂N+-∂N-+ = 4P/N³, ∂²E/∂N++∂N+- (and the three like it) = 2(P − M)/N³
  const N = 1000, P = 800, M = 200, sp = 20, sm = 10;
  const d1p = 2 * M / N ** 2, d1m = -2 * P / N ** 2, dpp = -4 * M / N ** 3, dmm = 4 * P / N ** 3, dpm = 2 * (P - M) / N ** 3;
  const second = 0.5 * (4 * (dpp * sp * sp) ** 2 + 4 * (dmm * sm * sm) ** 2 + 8 * (dpm * sp * sm) ** 2);  // 4 + 4 ordered pairs within, 8 across
  const want = Math.sqrt(2 * (d1p * sp) ** 2 + 2 * (d1m * sm) ** 2 + second);
  close(row.E.e, want, 1e-12, "σ_E");
  assert.equal(row.r, null, "√ of a negative number: empty");
  assert.deepEqual(why, { r: "sqrt_negative" });
  const text = csv(cols, [{ cols: row }]);
  const line = text.trim().split("\n")[1].split(",");
  assert.deepEqual(line.slice(-2), ["", ""], "an empty cell is empty in the CSV, never «null»");
  const miss = {};
  assert.equal(rowOf(cols, { ...rd, c_pp: null }, miss).E, null);
  assert.equal(miss.E, "missing");
});

test("the screen's time scale and its label (F1): speed, «world», normal or slow, the world's own unit", async () => {
  const { speedOf, factorText, timeLabel, worldTime } = await import("../explore.js");
  assert.equal(speedOf({}, null), 1, "no speed: real time");
  assert.equal(speedOf({ speed: 5e-8 }, { speed: 3 }), 5e-8);
  assert.equal(speedOf({ speed: "world" }, { speed: 0.0083 }), 0.0083, "the point's own default speed");
  assert.equal(speedOf({ speed: "world" }, {}), 1);
  assert.equal(factorText(1.02), "real time");
  assert.equal(factorText(1 / 120), "slow motion ×120");
  assert.equal(factorText(2.5), "sped up ×2.5");
  assert.equal(factorText(5e-8), "slow motion ×2·10⁷");
  assert.equal(factorText(1 / 1.2e6), "slow motion ×1.2·10⁶");  // from 10⁶ on in powers of ten (W37)
  assert.equal(factorText(4.8e6), "sped up ×4.8·10⁶");
  assert.equal(factorText(999_400), "sped up ×999,400");
  assert.equal(worldTime(2e-9, null), "2 ns");
  assert.equal(worldTime(0.0493, { units: { t_show: { unit: "GM/c³", s: 4.93e-5 } } }), "1,000\u00a0GM/c³");
  assert.equal(timeLabel({ tt: 0.5, tEnd: 2, speed: 0.25, rate: 1 }), "world 500 ms · slow motion ×4 · 2.00 s / 8.00 s");
  assert.equal(timeLabel({ tt: 0.5, tEnd: 2, speed: 0.25, rate: 0.25 }), "world 500 ms · slow motion ×16 · 2.00 s / 8.00 s", "slow: a quarter");
});

test("a slider's detent labels never collide (EX2, W35: «4042», «885»); the last detent always labelled", async () => {
  const { detentLabels } = await import("../explore.js");
  const idx = (on) => on.flatMap((x, i) => (x ? [i] : []));
  const byIndex = (n) => Array.from({ length: n }, (_, i) => (100 * i) / Math.max(1, n - 1));
  const byValue = (v) => v.map((x) => (100 * (x - v[0])) / (v[v.length - 1] - v[0]));
  // u35's reflection bench, 38 angles at equal spacing (the site): every 4th, 61° (index 32) and 85° (37), not 77/85
  const TH = [0, 10, 20, 30, ...Array.from({ length: 30 }, (_, i) => 33 + i), 66, 70, 80, 85];
  const on = detentLabels(TH.map(String), byIndex(TH.length));
  assert.deepEqual(idx(on), [0, 4, 8, 12, 16, 20, 24, 28, 32, 37], "36 (66°) dropped: it would touch 85°");
  // u35's polarisation θ, 12 values placed by value (a server): 40° and 42° may not both be labelled
  const POL = [35, 40, 42, 45, 48, 51, 54, 57, 60, 65, 70, 80];
  const onP = detentLabels(POL.map(String), byValue(POL));
  assert.deepEqual(idx(onP), [0, 2, 4, 6, 8, 10, 11]);
  // the same 12 values at equal spacing (the site): every one fits
  assert.ok(detentLabels(POL.map(String), byIndex(12)).every(Boolean));
  // no two labels closer than their half-widths plus 4 px in a 290 px row, for grids of every size
  for (const n of [1, 2, 3, 7, 12, 13, 25, 38, 61, 120]) {
    const texts = Array.from({ length: n }, (_, i) => (i * 2.5).toFixed(1)), pos = byIndex(n), got = idx(detentLabels(texts, pos));
    assert.ok(got.length >= Math.min(n, 2) && got[0] === 0 && got[got.length - 1] === n - 1, `n=${n}: first and last labelled`);
    for (let j = 1; j < got.length; j++) {
      const a = got[j - 1], b = got[j], need = ((texts[a].length + texts[b].length) * 7 + 12) / 2 + 4;
      assert.ok(((pos[b] - pos[a]) / 100) * 290 >= need, `n=${n}: ${a} and ${b} overlap`);
    }
  }
  assert.deepEqual(detentLabels([], []), []);
});

test("compound controls (F3): a value as the parameters it sets; its name; the passport names the parameters", async () => {
  const { expandValues, valueText, valueUnitText, valuesText, diffText } = await import("../explore.js");
  const D = { param: "delta", id: "delta", label: "Δ", unit: "°", values: [0, 22.5, 45], sets: { a_deg: [0, 0, 0], b_deg: [0, 22.5, 45] } };
  const M = { param: "media", id: "media", label: "Media", values: ["aw", "ag"], labels: ["air → water", "air → glass"], sets: { n0: [1, 1], ns: [1.33, 1.5] } };
  assert.deepEqual(expandValues([D, M], { delta: 22.5, media: "ag", other: 3 }), { a_deg: 0, b_deg: 22.5, n0: 1, ns: 1.5, other: 3 });
  assert.equal(valueText(M, "ag"), "air → glass");
  assert.equal(valueUnitText(D, 22.5), "22.5°");
  const params = [{ id: "a_deg", label: "a", unit: "°" }, { id: "b_deg", label: "b", unit: "°" }, { id: "n0", label: "n₀" }, { id: "ns", label: "n_s" }];
  assert.equal(valuesText([D], { delta: 22.5 }, params), "Δ 22.5° (a 0°, b 22.5°)");
  assert.equal(valuesText([M], { media: "aw" }, params), "Media air → water (n₀ 1, n_s 1.33)");
  assert.equal(diffText([D, M], { delta: 0, media: "ag" }, { delta: 22.5, media: "ag" }), "Δ 0°", "a trace names the control's value");
});

test("readouts with an error and a reference; the CSV of the shown point (F7)", async () => {
  const { measText, pointCsv } = await import("../explore.js");
  const S = { id: "S", label: "S", unit: "", sigma: "S_se", ref: "S_law", ref_label: "law" };
  assert.deepEqual(measText(S, { S: 2.8643, S_se: 0.0402, S_law: 2.8284 }), { value: "2.864 ± 0.040", ref: "(law 2.828)" });
  const adv = { id: "adv", label: "advance", unit: "°", ref: "adv_ref", ref_label: "formula" };
  assert.deepEqual(measText(adv, { adv: 52.15512, adv_ref: 52.1549 }), { value: "52.155°", ref: "(formula 52.155°)" });
  assert.deepEqual(measText({ id: "x", unit: "m" }, { x: 23.9 }), { value: "23.90\u00a0m", ref: null });
  assert.deepEqual(measText({ id: "n", unit: "" }, { n: 6 }), { value: "6", ref: null }, "a count");
  assert.deepEqual(measText({ id: "v", unit: "m/s", sigma: "e" }, { v: 3.1537, e: 0.1235 }), { value: "3.15 ± 0.12\u00a0m/s", ref: null });
  assert.deepEqual(measText(S, { S: null }), { value: null, ref: null }, "not reached");
  assert.equal(measText({ id: "x", ref: "y" }, { x: 1, y: 1 }).ref, "(reference 1.0000)", "the default label");
  const W = { frames: [{ t: 0, meta: { meas: { S: null, S_se: null, S_law: 2.83, n: 0 } } }, { t: 0.1, meta: { meas: { S: 2.9, S_se: 0.1, S_law: 2.83, n: 12 } } },
    { t: 0.2, meta: { meas: { S: 2.85, S_se: 0.07, S_law: 2.83, n: 25 } } }] };
  const ms = [S, { id: "S_se", label: "σS" }, { id: "S_law", label: "S law" }, { id: "n", label: "pairs" }];
  const text = pointCsv(W, 0.1, ms, (m) => m.label);
  assert.equal(text, "t, s,S,σ S,S law,pairs\n0,,,2.83,0\n0.1,2.9,0.1,2.83,12\n".replace("t, s", '"t, s"'));
});

test("review R2-P: the error to two significant digits after rounding; a residue of an exact formula is 0; the plot's ticks", async () => {
  const { errDecimals, pmText, valueText, valueUnitText, rawValueText } = await import("../explore.js");
  const { plotTicks, browserStorage, csvFormat } = await import("../lab.js");
  assert.equal(pm(1.5, 0.0996), "1.50 ± 0.10", "0.0996 rounds to 0.10, two significant digits");
  assert.equal(pm(12345, 1234), "12,300 ± 1,200", "an error of 1234 is 1200");
  assert.equal(errDecimals(0.0996), 2);
  assert.deepEqual(pmText(0.5, 0.25), ["0.50", "0.25"]);
  assert.equal(readingText({ division: 0.01, error: 0.1 }, { v: 0.74, e: 0.1 }), "0.74 ± 0.10", "F14: the same decimals");
  // F13: 3 cos 2Δ − cos 6Δ at Δ = 45° is 0 (inputs exact)
  const cols = [{ id: "d", label: "Δ", from: "delta" }, { id: "f", label: "f", expr: "3 * cosd(2 * d) - cosd(6 * d)" }];
  const r = rowOf(cols, { delta: { v: 45, e: 0 } });
  assert.equal(r.f.v, 0); assert.equal(r.f.e, 0); assert.equal(pm(r.f.v, r.f.e), "0.000");
  const r2 = rowOf(cols, { delta: { v: 30, e: 0 } });
  close(r2.f.v, 3 * 0.5 + 1, 1e-14, "a non-zero exact value is kept");
  // F12: ticks from their index, the zero tick exactly 0, at most 13
  assert.deepEqual(plotTicks(-0.3, 0.3), [-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3]);
  assert.ok(plotTicks(-0.7, 0.9).includes(0) && plotTicks(-0.7, 0.9).every((v) => v === 0 || Math.abs(v) > 1e-3));
  assert.ok(plotTicks(1, 1 + 1e-14).length <= 13, "a range of a few ulps does not loop");
  assert.deepEqual(plotTicks(1, 1), []);
  // F9: a select's raw value is never a msgid (u35's "s" is not seconds), a world's labels name it
  assert.equal(valueText({ values: ["s", "p"] }, "s"), "s");
  assert.equal(valueText({ values: ["ideal", "real"], labels: ["ideal analyser", "real analyser"] }, "real"), "real analyser");
  assert.equal(rawValueText(false), "off");
  assert.equal(valueUnitText({ unit: "°", values: [30] }, 30), "30°");
  // F4: no storage at all (here: no window) gives a storage that keeps nothing
  const st = browserStorage();
  assert.equal(st.getItem("x"), null); st.setItem("x", "1"); assert.equal(st.getItem("x"), null);
  assert.deepEqual(loadRows(st, "k", "key"), { rows: [], dropped: 0 });
  // F7, F18: the set-up's columns in the CSV; Russian: «;» and the decimal comma
  assert.deepEqual(csvFormat("ru"), { sep: ";", dec: "," });
  assert.deepEqual(csvFormat("en"), { sep: ",", dec: "." });
  const cs = [{ id: "th", label: "θ, °", from: "table" }, { id: "R", label: "R", expr: "0" }];
  const rows = [{ values: { theta: 30, pol: "s", glass: "bk7" }, cols: { th: { v: 30, e: 0 }, R: { v: 0.0362, e: 0.0012 } } }];
  const setup = [{ param: "pol", label: "Polarisation", text: (v) => v }, { param: "glass", label: "Glass, side", text: () => "N-BK7 from air" }];
  assert.equal(csv(cs, rows, (c) => c.label, { setup }),
    "Polarisation,\"Glass, side\",\"θ, °\",\"σ θ, °\",R,σ R\ns,N-BK7 from air,30,0,0.0362,0.0012\n");
  assert.equal(csv(cs, rows, (c) => c.label, { ...csvFormat("ru"), setup }),
    "Polarisation;Glass, side;θ, °;σ θ, °;R;σ R\ns;N-BK7 from air;30;0;0,0362;0,0012\n");
});

test("a scrubbed frame keeps its own time on a large shared clock (X-F, COORD 2026-11-19)", async () => {
  const { localT } = await import("../explore.js");
  const L = 123456.789, t = 0.1 + 0.2, clock = L + t;
  const shot = { pt: { W: {}, tEnd: 10 }, launchedAt: L, pin: { clock, at: L, t } };
  assert.equal(localT(shot, clock), t, "the frame's own time");
  assert.equal(localT({ ...shot, launchedAt: clock }, clock), 0, "relaunched: the pin of the earlier launch is not used");
  assert.ok(Math.abs(localT(shot, clock + 1) - (t + 1)) < 1e-9, "the clock moved on: its own time");
});

test("EX2b F3-2: an instrument reading a log10 measurable reads the logarithm and writes it as a power of ten", async () => {
  const { withLog10, csv: csvOf } = await import("../lab.js");
  const ms = [{ id: "p_binom", label: "p", log10: true }, { id: "j", label: "J" }];
  const pr = { kind: "readout", label: "p (binomial)", unit: "", division: 0.1, error: 0, error_note: "computed from the counts", reads: "p_binom" };
  // the flag comes from the world's header (its measurables), never from the instrument's own declaration
  const P = withLog10(pr, ms);
  assert.equal(P.log10, true);
  assert.equal(withLog10({ ...pr, reads: "j" }, ms).log10, undefined, "another measurable: unchanged");
  assert.equal(withLog10({ ...pr, reads: "control:eta" }, ms).log10, undefined, "a set-up value: unchanged");
  assert.equal(withLog10(pr, null).log10, undefined, "no header yet: unchanged");
  assert.equal(withLog10(undefined, ms), undefined);
  // the reading: the logarithm to the division, marked as one; an exact one written «10^−149.9»
  const r = reading(P, -149.874);
  assert.deepEqual(r, { v: -149.9, e: 0, log10: true });
  assert.equal(readingText(P, r), "10^−149.9");
  assert.equal(readingText(pr, r), "10^−149.9", "the reading's own mark suffices (a row restored from the browser's storage)");
  // with a declared error: the logarithm and its error to the same decimals, in brackets
  const Pe = withLog10({ ...pr, error: 0.05 }, ms);
  assert.deepEqual(reading(Pe, -1523.44), { v: -1523.4, e: 0.05, log10: true });
  assert.equal(readingText(Pe, reading(Pe, -1523.44)), "10^(−1523.40 ± 0.05)", "no thousands separator in an exponent");
  // the step's list of instruments says that the division and the error are of the logarithm
  assert.equal(instrumentText(P), "on the log₁₀ scale: division 0.1; exact: computed from the counts");
  assert.equal(instrumentText(Pe), "on the log₁₀ scale: division 0.1, error ±0.05");
  // a label that names the logarithm already says the scale (u37's «log₁₀ p, …»; step I-F): not twice
  assert.equal(instrumentText({ ...P, label: "log₁₀ p, the binomial bound" }), "division 0.1; exact: computed from the counts");
  // the CSV: the column «log₁₀ …» with the logarithm and its error (a spreadsheet cannot hold 10⁻¹⁵²³)
  const cols = [{ id: "p", label: "p", from: "pb" }, { id: "n", label: "N", from: "n" }];
  const rows = [{ cols: rowOf(cols, { pb: reading(Pe, -1523.44), n: { v: 7, e: 2.6 } }) }];
  assert.equal(csvOf(cols, rows, (c) => c.label), "log₁₀ p,σ log₁₀ p,N,σ N\n-1523.4,0.05,7,2.6\n");
  // nothing else changes: a plain readout keeps its reading and its text
  assert.deepEqual(reading(pr, -149.874), { v: -149.9, e: 0 });
  assert.equal(readingText(pr, reading(pr, -149.874)), "−149.9");
});
