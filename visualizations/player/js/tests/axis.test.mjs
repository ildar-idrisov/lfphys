// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The framework's additions of batch EX3, step F-L (design lfphys/sources/explore_EX3_lenses_2026-11-29_design.md §5.3):
//  - F-L1, frames that are positions: a new set-up opens at its position nearest the one shown (explore.js nearestFrame),
//    the slider's label is the axis's measurable at the frame («Screen 26.11 mm», axisText), «CSV of this point» heads
//    its first column with the axis and fills it with the measurable (pointCsv's tOf; the default unchanged); on an axis
//    step a lab's row is at its position (lab.js placeRow: row.at), so the same set-up at another position is a new row;
//  - F-L2, the view switch: the modes a view module declares (modesOf: two or more of "2d", "3d", each once) and the
//    one the address asks for (modeFrom: &view=…, else the first);
//  - F-L3, images in a point: the images headless.quantize_image packs (rgb6, rgb6sqrt: one 6-bit code per byte) are
//    read by the player's decoder, unchanged, bit for bit as protocol.dequantize reads them (the shared fixture
//    fixtures/rgb6_cases.json, made by fixtures/make_rgb6_cases.py), and they are the 6-bit levels.
// Run from visualizations/: node --test player/js/tests/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { setCatalogue } from "../i18n.js";
import { axisText, axisValue, modeFrom, modesOf, nearestFrame, pointCsv, readoutText } from "../explore.js";
import { dequantize } from "../api.js";
import { placeRow } from "../lab.js";

setCatalogue({});
const fr = (t, meas = {}) => ({ t, meta: { meas } });

test("F-L1: a new set-up opens at its position nearest the one shown (the earlier one at a tie)", () => {
  const F = [fr(0), fr(15), fr(30), fr(86.1), fr(94.2)];
  assert.equal(nearestFrame(F, 20), 1);
  assert.equal(nearestFrame(F, 23), 2);
  assert.equal(nearestFrame(F, 22.5), 1);  // a tie: the earlier position
  assert.equal(nearestFrame(F, 90), 3);
  assert.equal(nearestFrame(F, 90.5), 4);
  assert.equal(nearestFrame(F, -5), 0);
  assert.equal(nearestFrame(F, 1e6), 4);
  assert.equal(nearestFrame(F, NaN), 0);
  assert.equal(nearestFrame([], 3), 0);
  assert.equal(nearestFrame([fr(-3), fr(-1)], -1.9), 1);  // a coordinate below zero: the world's own
});

test("F-L1: the slider's label is the axis's measurable at the frame, with its label and unit", () => {
  const axis = { label: { $t: "Screen" }, unit: { $t: "mm" }, measurable: "screen_z" };
  assert.equal(axisText(axis, fr(86.11, { screen_z: 26.113295 })), "Screen 26.11 mm");
  assert.equal(axisText(axis, fr(0, { screen_z: -60 })), `Screen ${readoutText(-60, 4)} mm`);
  assert.equal(axisText(axis, fr(110.3, { screen_z: 150.26 })), "Screen 150.3 mm");
  assert.equal(axisText(axis, fr(1, {})), "Screen —");  // not given at this frame: a dash, no unit
  assert.equal(axisText(axis, fr(1, { screen_z: Infinity })), "Screen —");
  assert.equal(axisValue(axis, fr(1, { screen_z: 2.5 })), 2.5);
  assert.equal(axisValue(axis, null), null);
  assert.equal(axisText({ label: "θ", unit: "°", measurable: "a" }, fr(0, { a: 12.5 })), "θ 12.50°");
});

test("F-L1: «CSV of this point» of an axis screen: every position, its first column the axis's measurable", () => {
  const W = { frames: [fr(0, { screen_z: -60, spot_w: 0.25 }), fr(86.1, { screen_z: 26.1, spot_w: 0.127 })] };
  const ms = [{ id: "screen_z" }, { id: "spot_w" }];
  const fmt = { sep: ",", dec: "." };
  assert.equal(pointCsv(W, 86.1, ms, (m) => m.id, "Screen, mm", fmt, (f) => f.meta.meas.screen_z),
    "\"Screen, mm\",screen_z,spot_w\n-60,-60,0.25\n26.1,26.1,0.127\n");
  // the default is as before: the frame's t
  assert.equal(pointCsv(W, 86.1, ms, (m) => m.id, "t, s", { sep: ";", dec: "," }),
    "t, s;screen_z;spot_w\n0;-60;0,25\n86,1;26,1;0,127\n");
  // a position without the measurable: an empty cell, never 0
  assert.equal(pointCsv({ frames: [fr(5, {})] }, 5, [], (m) => m.id, "z", fmt, (f) => f.meta.meas.z), "z\n\n");
});

test("F-L1: on an axis step a row is at its position: the same set-up elsewhere is a new row, at the same place replaced", () => {
  const row = (at, v = 1) => ({ values: { f_mm: 100 }, at, cols: { w: v } });
  let r = placeRow([], row(30));
  r = placeRow(r.rows, row(45));
  assert.equal(r.rows.length, 2);
  assert.equal(r.replaced, false);
  r = placeRow(r.rows, row(30, 2));
  assert.deepEqual([r.rows.length, r.n, r.replaced, r.rows[0].cols.w], [2, 1, true, 2]);
  // a step in time: rows without a position, one per set-up as before
  r = placeRow([{ values: { h: 1 } }], { values: { h: 1 } });
  assert.deepEqual([r.rows.length, r.replaced], [1, true]);
});

test("F-L2: the view's modes and the one the address asks for", () => {
  assert.deepEqual(modesOf({ MODES: ["2d", "3d"] }), ["2d", "3d"]);
  assert.deepEqual(modesOf({ MODES: ["3d", "2d"] }), ["3d", "2d"]);
  assert.deepEqual(modesOf({ MODES: ["2d", "3d", "3d"] }), ["2d", "3d"]);
  assert.deepEqual(modesOf({ MODES: ["2d"] }), []);  // one view: no switch
  assert.deepEqual(modesOf({ MODES: ["2d", "4d"] }), []);
  assert.deepEqual(modesOf({}), []);
  assert.deepEqual(modesOf(null), []);
  assert.equal(modeFrom(["2d", "3d"], "3d"), "3d");
  assert.equal(modeFrom(["2d", "3d"], "4d"), "2d");
  assert.equal(modeFrom(["2d", "3d"], null), "2d");
  assert.equal(modeFrom([], "3d"), null);
});

test("F-L3: an image's 6-bit codes decode bit for bit as in Python, to the 6-bit levels", () => {
  const cases = JSON.parse(readFileSync(new URL("./fixtures/rgb6_cases.json", import.meta.url), "utf-8"));
  assert.ok(cases.length >= 10 && cases.some((c) => c.enc === "rgb6sqrt"));
  for (const c of cases) {
    const codes = Uint8Array.from(c.codes);
    assert.ok(codes.every((v) => v <= 63), `${c.case}: codes 0…63`);
    assert.equal(c.q.bits, 6);
    const out = dequantize(codes, "u1", c.q, c.shape);
    const bits = Array.from(new Uint32Array(out.buffer, out.byteOffset, out.length), (x) => x.toString(16).padStart(8, "0"));
    assert.deepEqual(bits, c.bits, `${c.case}: bits`);
    const lo = c.q.lo ?? 0;
    for (let i = 0; i < codes.length; i++) {
      const r = codes[i] / 63, want = Math.fround(c.enc === "rgb6sqrt" ? c.span * r * r : lo + r * c.span);
      const ulp = Math.max(Math.abs(want) * 2 ** -23, 2 ** -149);
      assert.ok(Math.abs(out[i] - want) <= 2 * ulp, `${c.case}: element ${i} is the level ${codes[i]}/63 (${out[i]} vs ${want})`);
    }
  }
});
