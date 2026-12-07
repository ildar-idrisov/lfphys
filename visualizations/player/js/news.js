// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The «new» badge (the owner, 2026-12-05: «ок, делаем оба варианта», AGENTS.md §1; visualizations/RULES.md «New worlds
// and screens»): new worlds and new screens are marked «new» on the start page (the audience's tile, the world's card,
// the screen's button) and on the demonstration page (the screen's tab, the folded select's option) for a limited
// time after they went public. The list is one static file of the player, assets/news.json, served at
// static/assets/news.json by the server (its /static/) and by the public site (site/build.py copies the player), so
// both show the same badges:
//
//   { "days": 30,                                   the period, one constant: a badge shows while now < date + days
//     "new": { "<world>": "YYYY-MM-DD" | null,      a new world (its screens are new with it: not marked one by one)
//              "<world>/<screen>": "YYYY-MM-DD" | null },  a new screen of a world public before
//     "known": [ "<world>", "<world>/<screen>", … ] }      public before: no badge (site/news.py's completeness check)
//
// A date is the day it went public on the site (UTC); null means not public yet (shown as new: a server's own new
// world; site/build.py writes the build's date into the site's copy, and the date of the deploy is set in the file at
// the deploy). The viewer's clock decides; a file that does not load or does not parse marks nothing.
import { url } from "./base.js";

const DAY_MS = 86400000;
const DATE = /^\d{4}-\d{2}-\d{2}$/;

// the news file as read, normalised: { days, new: Map id → date string or null }; empty when absent or malformed
export function parseNews(j) {
  const out = { days: 0, new: new Map() };
  if (!j || typeof j !== "object") return out;
  const days = Number(j.days);
  out.days = Number.isFinite(days) && days > 0 ? days : 0;
  for (const [id, d] of Object.entries(j.new && typeof j.new === "object" ? j.new : {})) {
    if (d === null || (typeof d === "string" && DATE.test(d) && !Number.isNaN(Date.parse(`${d}T00:00:00Z`)))) out.new.set(id, d);
  }
  return out;
}

// whether an id of the file ("<world>" or "<world>/<screen>") is new at the time now (ms since the epoch): listed, and
// either not public yet (null) or public for less than the period: until the date's midnight UTC plus «days» days
export function isNewId(news, id, now = Date.now()) {
  if (!news || !news.new || !news.new.has(id) || !(news.days > 0)) return false;
  const d = news.new.get(id);
  if (d === null) return true;
  const t0 = Date.parse(`${d}T00:00:00Z`);
  return now < t0 + news.days * DAY_MS;
}
// the date shown beside a badge (the file's date), or null (not public yet)
export function newSince(news, id) { return news && news.new && news.new.has(id) ? news.new.get(id) : null; }

// a world is new itself
export const worldIsNew = (news, vid, now) => isNewId(news, vid, now);
// a screen is marked: new itself, in a world that is not new as a whole (a new world's screens are all new: its card
// says so once, and its tabs are not each marked)
export const screenIsNew = (news, vid, sid, now) => !worldIsNew(news, vid, now) && isNewId(news, `${vid}/${sid}`, now);
// the new screens of a catalogue entry (its screens' ids)
export const newScreensOf = (news, v, now) => ((v && v.screens) || []).filter((s) => screenIsNew(news, v.id, s.id, now)).map((s) => s.id);
// a world shows something new: itself or one of its screens
export const hasNews = (news, v, now) => !!v && (worldIsNew(news, v.id, now) || newScreensOf(news, v, now).length > 0);

// the file, read once per page (an absent or broken file: nothing is marked)
let loading = null;
export function loadNews() {
  if (!loading) {
    loading = fetch(url("static/assets/news.json"), { cache: "no-cache" })
      .then((r) => (r.ok ? r.json() : null)).then(parseNews, () => parseNews(null));
  }
  return loading;
}
