// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The «new» badge (the owner, 2026-12-05; news.js, assets/news.json; visualizations/RULES.md «New worlds and
// screens»): an entry is new while now < its date's midnight UTC + «days» days, or always while its date is null (not
// public yet); a new world's screens are not marked one by one; a malformed file or entry marks nothing; the committed
// file parses with every entry kept. Whether every world and screen of the registry is in the file is the Python
// side's (site/news.py, tests/test_site_registry.py). Run from visualizations/: node --test player/js/tests/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { hasNews, isNewId, newScreensOf, newSince, parseNews, screenIsNew, worldIsNew } from "../news.js";

const at = (iso) => Date.parse(iso);
const NEWS = parseNews({ days: 30, new: { "u34_orbits/kerr": "2026-11-28", s36_lenses: null, u45_power_electronics: "2026-12-10",
  "u45_power_electronics/soft": "2026-12-10" }, known: ["u34_orbits", "u34_orbits/watch"] });

test("a dated entry is new for «days» days from its date's midnight UTC, then not", () => {
  assert.equal(isNewId(NEWS, "u34_orbits/kerr", at("2026-11-28T00:00:00Z")), true);
  assert.equal(isNewId(NEWS, "u34_orbits/kerr", at("2026-12-06T12:00:00Z")), true);
  assert.equal(isNewId(NEWS, "u34_orbits/kerr", at("2026-12-27T23:59:59Z")), true, "the 30th day is still in");
  assert.equal(isNewId(NEWS, "u34_orbits/kerr", at("2026-12-28T00:00:00Z")), false, "28 Nov + 30 days");
  assert.equal(isNewId(NEWS, "u34_orbits/kerr", at("2027-03-01T00:00:00Z")), false);
});

test("null: not public yet, new at any time; an id not listed (or only «known») is never new", () => {
  assert.equal(isNewId(NEWS, "s36_lenses", at("2030-01-01T00:00:00Z")), true);
  assert.equal(newSince(NEWS, "s36_lenses"), null);
  assert.equal(newSince(NEWS, "u34_orbits/kerr"), "2026-11-28");
  assert.equal(isNewId(NEWS, "u34_orbits", at("2026-12-06T00:00:00Z")), false);
  assert.equal(isNewId(NEWS, "u34_orbits/watch", at("2026-12-06T00:00:00Z")), false);
});

test("a new world is marked once: its screens are not marked one by one; a screen of an older world is", () => {
  const now = at("2026-12-12T00:00:00Z");
  assert.equal(worldIsNew(NEWS, "u45_power_electronics", now), true);
  assert.equal(screenIsNew(NEWS, "u45_power_electronics", "soft", now), false);
  assert.equal(screenIsNew(NEWS, "u34_orbits", "kerr", now), true);
  const u34 = { id: "u34_orbits", screens: [{ id: "watch" }, { id: "explore" }, { id: "kerr" }, { id: "inspiral" }, { id: "lab" }] };
  assert.deepEqual(newScreensOf(NEWS, u34, now), ["kerr"]);
  assert.equal(hasNews(NEWS, u34, now), true);
  assert.equal(hasNews(NEWS, { id: "u34_orbits", screens: [] }, now), false);
  assert.equal(hasNews(NEWS, { id: "s36_lenses" }, now), true);
  // once the screen's period is over the world has nothing new
  assert.equal(hasNews(NEWS, u34, at("2026-12-28T00:00:00Z")), false);
});

test("a malformed file or entry marks nothing (no badge rather than a wrong one)", () => {
  const now = at("2026-12-06T00:00:00Z");
  for (const j of [null, undefined, "x", 3, [], {}, { days: 30 }, { new: { a: null } }, { days: -1, new: { a: null } }, { days: "x", new: { a: null } }]) {
    assert.equal(isNewId(parseNews(j), "a", now), false, JSON.stringify(j));
  }
  const bad = parseNews({ days: 30, new: { a: "2026-13-45", b: "28.11.2026", c: 20261128, d: "", e: "2026-11-28" } });
  assert.deepEqual([...bad.new.keys()], ["e"]);
  assert.equal(isNewId(null, "a", now), false);
});

test("the committed assets/news.json parses with every entry kept and a positive period", () => {
  const j = JSON.parse(readFileSync(new URL("../../assets/news.json", import.meta.url), "utf-8"));
  const n = parseNews(j);
  assert.ok(n.days > 0);
  assert.equal(n.new.size, Object.keys(j.new).length, "an entry the player would drop (a malformed date)");
  assert.ok(Array.isArray(j.known));
});
