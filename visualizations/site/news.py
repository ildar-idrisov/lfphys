# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The «new» badge's list (the owner, 2026-12-05: «ок, делаем оба варианта», ``AGENTS.md`` §1; ``visualizations/RULES.md``
«New worlds and screens»): ``player/assets/news.json``, which the player reads (``player/js/news.js``) on a server and
on the public site alike.

    python3 site/news.py            # the problems (exit 1), else what is new now and what has no date yet

The file::

    {"days": 30,                                    the badge's period: shown while now < date + days
     "new": {"<world>": "YYYY-MM-DD" | null,        a new world (its screens with it)
             "<world>/<screen>": "YYYY-MM-DD" | null},   a new screen of a world public before
     "known": ["<world>", "<world>/<screen>", …]}   public before the list's entries: no badge

A date is the day the entry went public on the site (UTC); ``null`` means not public yet: the player shows it as new,
``site/build.py`` writes the build's date into the site's copy (``stamp``), and the deploy's date is set in the file at
the deploy (``site/README.md``).

Completeness (the owner, 2026-11-12: whatever is added is registered everywhere automatically, and a check fails when
anything is missing): every world of the registry (its own folders; the test worlds of ``LFVIZ_EXTRA`` are not public)
and every screen of it is in ``known`` or in ``new`` (a screen also through its world's entry), and every entry names
one of them. So a world or a screen added later fails ``tests/test_site_registry.py`` and ``site/check.py`` until it is
listed: as new (with ``null`` until its deploy) or, when it is not to be marked, as known. An entry whose period is over
may stay (it marks nothing) or move into ``known`` (a world's screens with it).
"""

from __future__ import annotations

import argparse
import copy
import datetime as _dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIZ = HERE.parent  # visualizations/
NEWS = VIZ / "player" / "assets" / "news.json"
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read(path: Path = NEWS) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(news: dict, path: Path):
    """The file as it is kept: two spaces, UTF-8, the entries in their order."""
    Path(path).write_text(json.dumps(news, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def date_of(text) -> _dt.date | None:
    """A ``YYYY-MM-DD`` date, else None."""
    if not isinstance(text, str) or not DATE.match(text):
        return None
    try:
        return _dt.date.fromisoformat(text)
    except ValueError:
        return None


def catalogue_of_registry() -> dict[str, list[str]]:
    """{world: [its screens' ids]} of the registry's own worlds (its folder; not the test worlds of ``LFVIZ_EXTRA``)."""
    sys.path.insert(0, str(VIZ / "server"))
    from lfviz import registry  # noqa: PLC0415
    out = {}
    for vid in registry.viz_ids():
        if registry.folder(vid).resolve().parent != registry.ROOT:
            continue
        out[vid] = [s["id"] for s in registry.screens_of(registry.load(vid)) or []]
    return out


def problems(news, catalogue: dict[str, list[str]]) -> list[str]:
    """What is wrong with the list against a catalogue {world: [screen ids]}: its form, a bad date, an entry in both
    lists or naming nothing, a world or a screen in neither."""
    out = []
    if not isinstance(news, dict):
        return ["the news file is not a JSON object"]
    days = news.get("days")
    if not isinstance(days, int) or isinstance(days, bool) or days <= 0:
        out.append(f"days {days!r}: a whole number of days above 0")
    new = news.get("new")
    known = news.get("known")
    if not isinstance(new, dict):
        out.append("«new» is not an object {id: date or null}")
        new = {}
    if not isinstance(known, list) or not all(isinstance(x, str) for x in known):
        out.append("«known» is not a list of ids")
        known = []
    for k, d in new.items():
        if d is not None and date_of(d) is None:
            out.append(f"new {k}: {d!r} is not a date YYYY-MM-DD (or null: not public yet)")
    dup = sorted({x for x in known if known.count(x) > 1})
    if dup:
        out.append(f"known lists twice: {', '.join(dup)}")
    both = sorted(set(new) & set(known))
    if both:
        out.append(f"in «new» and in «known»: {', '.join(both)}")
    ids = set(catalogue) | {f"{w}/{s}" for w, ss in catalogue.items() for s in ss}
    for k in sorted(set(new) | set(known)):
        if k not in ids:
            out.append(f"{k}: no such world or screen in the registry")
    have = set(new) | set(known)
    for w, ss in sorted(catalogue.items()):
        if w not in have:
            out.append(f"{w}: a world neither new nor known (player/assets/news.json: add it to «new» with null until "
                       f"its deploy, or to «known»)")
        for s in ss:
            sid = f"{w}/{s}"
            if sid not in have and w not in new:
                out.append(f"{sid}: a screen neither new nor known (player/assets/news.json: add it to «new» with null "
                           f"until its deploy, or to «known»)")
    return out


def undated(news: dict) -> list[str]:
    """The entries not public yet (``null``)."""
    return [k for k, d in (news.get("new") or {}).items() if d is None]


def stamp(news: dict, day: _dt.date) -> dict:
    """A copy with every ``null`` date set to ``day`` (``site/build.py``: the site's copy carries the build's date, so
    that a badge on the site ends even when the deploy's date was not set in the file)."""
    out = copy.deepcopy(news)
    for k, d in (out.get("new") or {}).items():
        if d is None:
            out["new"][k] = day.isoformat()
    return out


def is_new(news: dict, key: str, today: _dt.date) -> bool:
    """The player's rule (``news.js isNewId``) on whole days: listed, and not public yet or today < date + days."""
    new = news.get("new") or {}
    if key not in new:
        return False
    d = date_of(new[key])
    return new[key] is None or (d is not None and today < d + _dt.timedelta(days=int(news.get("days") or 0)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check the «new» badge's list (player/assets/news.json) against the "
                                             "registry and say what is new today.")
    ap.add_argument("--file", default=str(NEWS), help="the list (default player/assets/news.json)")
    a = ap.parse_args(argv)
    news = read(Path(a.file))
    bad = problems(news, catalogue_of_registry())
    for p in bad:
        print(f"FAIL {p}")
    today = _dt.datetime.now(_dt.timezone.utc).date()
    now = [k for k in (news.get("new") or {}) if is_new(news, k, today)]
    print(f"new today ({today}): {', '.join(now) or 'nothing'}")
    if undated(news):
        print(f"not public yet (null; set the deploy's date at the deploy): {', '.join(undated(news))}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
