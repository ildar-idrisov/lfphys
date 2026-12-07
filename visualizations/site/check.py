# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The completeness and budget check of a built site (design of the start page §4.3, §5.4). It fails (exit code 1) when

* a world or a recording of the registry is missing from ``site-manifest.json``, or its key differs from the one the
  registry gives now (stale), or its state is not ``present``;
* a file named in the manifest or in a recordings index is missing, or its size or sha256 differs;
* a page (``index.html``, ``run.html``, ``legal.html``, ``worksheet.html`` once the player has it) lacks ``lf-mode=static``, ``lf-base`` equal to the base, or the
  import map with ``"/static/"`` and ``"/viz/"`` mapped relative; ``404.html`` lacks its metas; a page has an absolute
  ``/static``, ``/api`` or ``/viz`` address outside the import map;
* a catalogue file (``api/viz.json``, ``api/viz/<id>.json``, ``api/planned.json``, ``api/audiences.json``,
  ``api/recordings.json``, ``api/health.json``, ``aliases.json``) or ``static/locales/<lang>.json`` of a language of ``LANGUAGES.md`` is missing;
* a catalogue world has no ``viz/<id>/view.js``, or its ``picture`` no ``images/<id>.jpg`` (site review F5);
* a script of the site (``static/**/*.js``, ``viz/**/*.js``) has an absolute server address in a string literal
  (``"/api…"``, ``"/run…"``, ``"/runs…"``, ``"/settings…"``, ``"/legal…"``, ``"/recordings…"``, ``"/images…"``,
  ``"/ws…"``; ``/static/`` and ``/viz/`` go through the import map) outside a comment (F5);
* a recording's index entry counts a check that ends failed (``checks.failed``; integrator D5);
* ``api/recordings.json`` lacks ``published`` or ``site``, or they differ from ``site/site.json`` (integrator D3, D4);
  its ``expected`` (per world: the version, the code hash and the keys of its recordings and atlases) is missing or
  differs from the registry's keys now (integrator D11: a server's player compares the site's atlas keys with its own);
* a budget's hard limit is exceeded (one recording 10 MB, one world 25 MB with its atlases, one atlas point 400 kB, one
  atlas 12 MB, one poster 400 kB, the site 900 MB); over a target (3 MB, 12 MB, 150 kB, 6 MB, 150 kB, 600 MB) it warns;
  the recordings accepted over their target (``sitelib.ACCEPTED``) are warned as "over target (accepted: <reason>)";
* an atlas of the registry (design of 2026-11-14 §1.3) is missing or stale, its manifest names no clock or two (EX2 §5
  F1: ``frame_dt`` or ``fps``; an axis screen's ``axis``, EX3 F-L1) or a compound control whose sets do not align with its values (F3), its pool (F10) is
  missing or differs from the manifest, its manifest disagrees with the index or
  with its files (the base's size and sha256, each point's size and hash8, the grid's size, a state naming no
  refusal), or it counts a check that ends failed (``check_atlases``).

* the «new» badge's list ``static/assets/news.json`` (``site/news.py``; the owner, 2026-12-05) is missing or malformed,
  has an entry without a date (``build.py`` dates them), names a world or a screen the site's catalogue has not, or
  leaves out one of the catalogue's (the registry's own worlds; a new world's entry covers its screens).

It warns on an index entry or a recording file the registry does not ask for (F13; ``build.py`` copies only the plan's),
and on the entries of ``player/assets/news.json`` not public yet (``null``: their date is set at the deploy).

    python3 site/check.py SITE [--base /lfphys/] [--allow-missing]

``--allow-missing`` turns a missing or stale recording into a warning (a local build before everything is recorded).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import news as N  # noqa: E402
import sitelib as L  # noqa: E402

from lfviz import registry  # noqa: E402
from lfviz.app import site_setting  # noqa: E402

PAGES = ("index.html", "run.html", "legal.html", "worksheet.html")


def pages(man: dict | None = None) -> tuple:
    """The pages a site must carry: ``PAGES``, ``worksheet.html`` only once the player has it (its source, or the
    manifest naming it)."""
    have = (L.VIZ / "player" / "worksheet.html").is_file() or "worksheet.html" in ((man or {}).get("pages") or [])
    return tuple(n for n in PAGES if n != "worksheet.html" or have)
IMPORTMAP = re.compile(r'<script\s+type="importmap"\s*>(.*?)</script>', re.S)
#: an absolute address of the server's kind in a page: an attribute value or a string literal starting with it
ABSOLUTE = re.compile(r"""(?:=|\(|\s)\s*["'`](/(?:static|api|viz)(?:/|["'`?]))""")
#: an absolute server address in a script's string literal (the import map carries /static/ and /viz/ only)
JS_ABSOLUTE = re.compile(r"""["'`](/(?:api|runs?|settings|legal|recordings|images|ws)(?:[/?#"'`$]|\$\{))""")
JS_COMMENT = re.compile(r"/\*.*?\*/|(?:^|(?<=\s))//.*?$", re.S | re.M)


def languages() -> list[str]:
    """The codes of ``LANGUAGES.md``'s table."""
    text = (L.REPO / "LANGUAGES.md").read_text(encoding="utf-8")
    return re.findall(r"^\|\s*`([a-z]{2,3})`\s*\|", text, re.M)


def absolute_paths(html: str) -> list[str]:
    """The absolute ``/static``, ``/api``, ``/viz`` addresses of a page outside its import map."""
    body = IMPORTMAP.sub("", html)
    return sorted({m.group(1) for m in ABSOLUTE.finditer(body)})


def js_absolute(text: str) -> list[str]:
    """The absolute server addresses in a script's string literals, comments left out."""
    return sorted({m.group(1).rstrip("\"'`$") for m in JS_ABSOLUTE.finditer(JS_COMMENT.sub("", text))})


class Report:
    def __init__(self):
        self.fails, self.warns = [], []

    def fail(self, msg):
        self.fails.append(msg)

    def warn(self, msg):
        self.warns.append(msg)


def check_pages(site: Path, base: str, rep: Report, man: dict | None = None):
    for name in pages(man) + ("404.html",):
        f = site / name
        if not f.is_file():
            rep.fail(f"page {name} is missing")
            continue
        html = f.read_text(encoding="utf-8")
        if not re.search(r'<meta\s+name="lf-mode"\s+content="static"', html):
            rep.fail(f"{name}: no <meta name=\"lf-mode\" content=\"static\">")
        if not re.search(r'<meta\s+name="lf-base"\s+content="%s"' % re.escape(base), html):
            rep.fail(f"{name}: no <meta name=\"lf-base\" content=\"{base}\">")
        if name == "404.html":
            continue
        maps = IMPORTMAP.findall(html)
        if len(maps) != 1:
            rep.fail(f"{name}: {len(maps)} import maps (one is needed)")
        else:
            try:
                imp = json.loads(maps[0]).get("imports", {})
            except ValueError:
                imp = {}
                rep.fail(f"{name}: the import map is not JSON")
            for key, want in (("/static/", "./static/"), ("/viz/", "./viz/")):
                if imp.get(key) != want:
                    rep.fail(f"{name}: the import map maps {key!r} to {imp.get(key)!r}, not {want!r}")
            for k, v in imp.items():
                if isinstance(v, str) and v.startswith("/"):
                    rep.fail(f"{name}: the import map's {k!r} points to an absolute {v!r}")
                elif isinstance(v, str) and v.startswith("./") and not (site / v[2:]).exists() and not v.endswith("/"):
                    rep.fail(f"{name}: the import map's {k!r} -> {v!r} is not in the site")
        bad = absolute_paths(html)
        if bad:
            rep.fail(f"{name}: absolute addresses outside the import map: {bad}")


def check_files(site: Path, man: dict, rep: Report):
    for rel, info in (man.get("files") or {}).items():
        f = site / rel
        if not f.is_file():
            rep.fail(f"{rel}: in the manifest, missing")
        elif f.stat().st_size != info.get("bytes") or L.sha256_file(f) != info.get("sha256"):
            rep.fail(f"{rel}: differs from the manifest (size or sha256)")
    need = ["api/viz.json", "api/planned.json", "api/audiences.json", "api/recordings.json", "api/health.json",
            "aliases.json"]
    need += [f"api/viz/{vid}.json" for vid in registry.viz_ids()]
    need += [f"static/locales/{code}.json" for code in languages()]
    for rel in need:
        if not (site / rel).is_file():
            rep.fail(f"{rel} is missing")
    try:  # every catalogue world's view module and picture (F5)
        cat = json.loads((site / "api" / "viz.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cat = []
    for d in cat:
        vid = d.get("id")
        if not vid or d.get("error"):
            continue
        if not (site / "viz" / vid / "view.js").is_file():
            rep.fail(f"viz/{vid}/view.js is missing (the world's view module)")
        if d.get("picture") and not (site / "images" / f"{vid}.jpg").is_file():
            rep.fail(f"images/{vid}.jpg is missing (api/viz.json names its picture)")
    for folder in ("static", "viz"):  # the scripts: no absolute server address (F5)
        for f in sorted((site / folder).rglob("*.js")) if (site / folder).is_dir() else []:
            bad = js_absolute(f.read_text(encoding="utf-8", errors="replace"))
            if bad:
                rep.fail(f"{f.relative_to(site).as_posix()}: absolute server addresses {bad}")
    try:  # the public site's setting as the player reads it (D3, D4)
        recs = json.loads((site / "api" / "recordings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        recs = None
    if isinstance(recs, dict):
        want = site_setting()
        if recs.get("published") is not want["published"] or recs.get("site") != want["url"]:
            rep.fail(f"api/recordings.json: published {recs.get('published')!r}, site {recs.get('site')!r}; "
                     f"site/site.json gives {want['published']!r}, {want['url']!r}")
        exp = recs.get("expected")
        if not isinstance(exp, dict):
            rep.fail("api/recordings.json: no expected keys (integrator D11)")
        else:
            for vid in L.demo_worlds():
                if exp.get(vid) != L.expected(plan_of(vid)):
                    rep.fail(f"api/recordings.json: expected[{vid}] differs from the registry's keys now")
            for vid in sorted(set(exp) - set(L.demo_worlds())):
                rep.fail(f"api/recordings.json: expected names {vid}, not a world with recordings")


def check_news(site: Path, rep: Report):
    """The «new» badge's list (``site/news.py``): the site's copy there, well formed and dated, naming every world and
    screen of the site's catalogue (the registry's own worlds, not the test worlds of ``LFVIZ_EXTRA``) and nothing
    else; the source's entries not public yet are a warning (their date is set at the deploy)."""
    rel = "static/assets/news.json"
    try:
        news = N.read(site / rel)
    except (OSError, ValueError):
        rep.fail(f"{rel} is missing or not JSON (player/assets/news.json; site/news.py)")
        return
    try:
        cat = json.loads((site / "api" / "viz.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cat = []
    own = {}
    for d in cat if isinstance(cat, list) else []:
        vid = d.get("id")
        if not vid:
            continue
        try:
            mine = registry.folder(vid).resolve().parent == registry.ROOT
        except KeyError:
            mine = True
        if mine:
            own[vid] = [s.get("id") for s in d.get("screens") or []]
    for p in N.problems(news, own):
        rep.fail(f"{rel}: {p}")
    if isinstance(news, dict) and N.undated(news):
        rep.fail(f"{rel}: entries without a date ({', '.join(N.undated(news))}): site/build.py dates them")
    try:
        src = N.read(N.NEWS)
    except (OSError, ValueError):
        src = {}
    und = N.undated(src) if isinstance(src, dict) else []
    if und:
        day = ((news.get("new") or {}) if isinstance(news, dict) else {}).get(und[0])
        rep.warn(f"player/assets/news.json: not public yet (null): {', '.join(und)}; this site's copy dates them "
                 f"{day} (the build's day): at the deploy set the deploy's date in the file (site/README.md)")


_PLANS: dict = {}


def plan_of(vid: str) -> dict:
    """``sitelib.planned_world``, once per world and check."""
    if vid not in _PLANS:
        _PLANS[vid] = L.planned_world(vid)
    return _PLANS[vid]


def check_recordings(site: Path, man: dict, rep: Report, allow_missing: bool):
    file_t, file_l = L.BUDGET["file"]
    world_t, world_l = L.BUDGET["world"]
    mworlds = man.get("worlds") or {}
    for vid in L.demo_worlds():
        plan = plan_of(vid)
        mw = mworlds.get(vid)
        if mw is None:
            rep.fail(f"{vid}: not in the site's manifest")
            continue
        idx = L.read_index(site / "recordings", vid) or {}
        entries = {e.get("id"): e for e in idx.get("recordings") or []}
        planned = {r["id"] for r in plan["recordings"]}
        for rid in sorted(set(entries) - planned, key=str):  # F13
            rep.warn(f"{vid}/{rid}: in the site's index, not asked for by the registry")
        named = {str(e.get("file")) for e in entries.values()}
        folder = site / "recordings" / vid
        for f in sorted(folder.iterdir()) if folder.is_dir() else []:
            if f.name not in ("index.json", "atlas") and f.name not in named:
                rep.warn(f"recordings/{vid}/{f.name}: a file its index does not name")
        total = 0
        for r in plan["recordings"]:
            m = (mw.get("recordings") or {}).get(r["id"])
            e = entries.get(r["id"])
            say = rep.warn if allow_missing else rep.fail
            if m is None or e is None:
                say(f"{vid}/{r['id']}: missing")
                continue
            if m.get("key") != r["key"] or e.get("key") != r["key"]:
                say(f"{vid}/{r['id']}: stale (key {e.get('key')}, the registry gives {r['key']})")
            f = site / "recordings" / vid / str(e.get("file"))
            if not f.is_file():
                rep.fail(f"{vid}/{r['id']}: its file {e.get('file')} is missing")
                continue
            if L.sha256_file(f) != e.get("sha256") or f.stat().st_size != e.get("bytes_gz"):
                rep.fail(f"{vid}/{r['id']}: {e.get('file')} differs from its index (sha256 or size)")
            ck = e.get("checks")
            if not isinstance(ck, dict):
                say(f"{vid}/{r['id']}: its index entry has no count of checks (recorded before recorder 2)")
            elif ck.get("failed"):
                rep.fail(f"{vid}/{r['id']}: {ck['failed']} check(s) end failed")
            n = f.stat().st_size
            total += n
            if n > file_l:
                rep.fail(f"{vid}/{r['id']}: {n / L.MB:.2f} MB is over the hard limit {file_l / L.MB:.0f} MB")
            elif n > file_t:
                why = L.accepted(vid, r["id"])
                rep.warn(f"{vid}/{r['id']}: {n / L.MB:.2f} MB is over the target {file_t / L.MB:.0f} MB"
                         + (f" (accepted: {why})" if why else ""))
        total += check_atlases(site, vid, plan, mw, idx, rep, allow_missing)
        if total > world_l:
            rep.fail(f"{vid}: {total / L.MB:.2f} MB is over the world's hard limit {world_l / L.MB:.0f} MB")
        elif total > world_t:
            why = L.accepted(vid)
            rep.warn(f"{vid}: {total / L.MB:.2f} MB is over the world's target {world_t / L.MB:.0f} MB"
                     + (f" (accepted: {why})" if why else ""))


def check_atlases(site: Path, vid: str, plan: dict, mw: dict, idx: dict, rep: Report, allow_missing: bool) -> int:
    """A world's atlases (design of 2026-11-14 §1.3, §1.8): each one the registry asks for is in the manifest and the
    index with its current key; its manifest agrees with the index (key, bytes) and with its files (the base's size and
    sha256; each point's size, its name's hash8 = its sha256, its state; the grid's size); no check ends failed; the
    point and atlas budgets. Returns the atlases' bytes (the world's budget counts them)."""
    pt_t, pt_l = L.BUDGET["point"]
    at_t, at_l = L.BUDGET["atlas"]
    say = rep.warn if allow_missing else rep.fail
    entries = {e.get("id"): e for e in idx.get("atlases") or []}
    planned = {a["id"] for a in plan["atlases"]}
    for aid in sorted(set(entries) - planned, key=str):
        rep.warn(f"{vid}/atlas {aid}: in the site's index, not asked for by the registry")
    adir = site / "recordings" / vid / "atlas"
    for d in sorted(adir.iterdir()) if adir.is_dir() else []:
        if d.name not in planned or d.name not in entries:
            rep.warn(f"recordings/{vid}/atlas/{d.name}: an atlas folder its index does not name")
    total = 0
    for a in plan["atlases"]:
        where = f"{vid}/atlas {a['id']}"
        m = (mw.get("atlases") or {}).get(a["id"])
        e = entries.get(a["id"])
        if m is None or e is None:
            say(f"{where}: missing")
            continue
        if m.get("key") != a["key"] or e.get("key") != a["key"]:
            say(f"{where}: stale (key {e.get('key')}, the registry gives {a['key']})")
        mf = site / "recordings" / vid / str(e.get("file"))
        try:
            man = json.loads(mf.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rep.fail(f"{where}: its manifest {e.get('file')} is missing or unreadable")
            continue
        if man.get("key") != e.get("key") or man.get("atlas") != a["id"]:
            rep.fail(f"{where}: its manifest disagrees with the index (key {man.get('key')}, atlas {man.get('atlas')})")
        n_grid = 1
        for c in man.get("controls") or []:
            n_grid *= len(c.get("values") or [])
            sets = c.get("sets")  # a compound control (EX2 §5 F3): one value of each parameter per grid value
            if sets is not None and (not isinstance(sets, dict) or not sets or any(
                    not isinstance(v, list) or len(v) != len(c.get("values") or []) for v in sets.values())):
                rep.fail(f"{where}: its compound control {c.get('param')}: the parameters it sets do not align with "
                         f"its values")
        clocks = [k for k in ("frame_dt", "fps", "axis") if man.get(k) is not None]  # EX2 §5 F1; EX3 F-L1: an axis
        if len(clocks) != 1:  # screen's frames are the world's positions, so it names no time clock
            rep.fail(f"{where}: its manifest names one clock, frame_dt, fps or an axis (frame_dt {man.get('frame_dt')!r}, "
                     f"fps {man.get('fps')!r}, axis {man.get('axis')!r})")
        pts = man.get("points") or []
        if len(pts) != n_grid:
            rep.fail(f"{where}: {len(pts)} points in its manifest, its grid has {n_grid}")
        b = man.get("base") or {}
        bf = mf.parent / str(b.get("file"))
        size = 0
        if not bf.is_file() or bf.stat().st_size != b.get("bytes_gz") or L.sha256_file(bf) != b.get("sha256"):
            rep.fail(f"{where}: its base {b.get('file')} is missing or differs from the manifest")
        else:
            size += bf.stat().st_size
        pl = man.get("pool")  # the blobs the points share (EX2 §5 F10)
        if pl is not None:
            pf = mf.parent / str(pl.get("file"))
            if not pf.is_file() or pf.stat().st_size != pl.get("bytes_gz") or L.sha256_file(pf) != pl.get("sha256"):
                rep.fail(f"{where}: its pool {pl.get('file')} is missing or differs from the manifest")
            else:
                size += pf.stat().st_size
        n_ref = len(man.get("refusals") or [])
        named = {b.get("file"), mf.name} | ({pl.get("file")} if pl else set())
        for i, pt in enumerate(pts):
            name, nbytes, state = (list(pt) + [None, None, None])[:3]
            if state:
                if not isinstance(state, int) or not 1 <= state <= n_ref:
                    rep.fail(f"{where}: point p{i}: state {state!r} names no refusal")
                continue
            named.add(name)
            f = mf.parent / str(name)
            if not name or not f.is_file():
                rep.fail(f"{where}: point p{i}: its file {name} is missing")
                continue
            n = f.stat().st_size
            h8 = str(name).rsplit(".", 3)[-3] if str(name).count(".") >= 3 else ""
            if n != nbytes or not L.sha256_file(f).startswith(h8) or len(h8) != 8:
                rep.fail(f"{where}: point p{i}: {name} differs from the manifest (size or hash)")
            size += n
            if n > pt_l:
                rep.fail(f"{where}: point p{i}: {n / 1e3:.0f} kB is over the hard limit {pt_l / 1e3:.0f} kB")
            elif n > pt_t and not L.accepted(vid, f"atlas:{a['id']}"):
                rep.warn(f"{where}: point p{i}: {n / 1e3:.0f} kB is over the target {pt_t / 1e3:.0f} kB")
        for f in sorted(mf.parent.iterdir()):
            if f.name not in named:
                rep.warn(f"recordings/{vid}/{Path(e['file']).parent.as_posix()}/{f.name}: a file its manifest does not name")
        if (man.get("checks") or {}).get("failed"):
            rep.fail(f"{where}: {man['checks']['failed']} check(s) end failed")
        if size > at_l:
            rep.fail(f"{where}: {size / L.MB:.2f} MB is over the atlas's hard limit {at_l / L.MB:.0f} MB")
        elif size > at_t:
            why = L.accepted(vid, f"atlas:{a['id']}")
            rep.warn(f"{where}: {size / L.MB:.2f} MB is over the atlas's target {at_t / L.MB:.0f} MB"
                     + (f" (accepted: {why})" if why else ""))
        total += size
    return total


def check_budgets(site: Path, rep: Report):
    pic_t, pic_l = L.BUDGET["poster"]
    for f in sorted((site / "images").glob("*.jpg")) if (site / "images").is_dir() else []:
        n = f.stat().st_size
        if n > pic_l:
            rep.fail(f"images/{f.name}: {n / 1e3:.0f} kB is over the hard limit {pic_l / 1e3:.0f} kB")
        elif n > pic_t:
            rep.warn(f"images/{f.name}: {n / 1e3:.0f} kB is over the target {pic_t / 1e3:.0f} kB")
    site_t, site_l = L.BUDGET["site"]
    total = sum(f.stat().st_size for f in site.rglob("*") if f.is_file())
    if total > site_l:
        rep.fail(f"the site: {total / L.MB:.0f} MB is over the hard limit {site_l / L.MB:.0f} MB")
    elif total > site_t:
        rep.warn(f"the site: {total / L.MB:.0f} MB is over the target {site_t / L.MB:.0f} MB")
    return total


def check(site: Path, base: str = "/lfphys/", allow_missing: bool = False) -> Report:
    rep = Report()
    _PLANS.clear()
    mf = site / "site-manifest.json"
    if not mf.is_file():
        rep.fail("site-manifest.json is missing")
        return rep
    man = json.loads(mf.read_text(encoding="utf-8"))
    if man.get("base") != base:
        rep.fail(f"the site was built for the base {man.get('base')!r}, not {base!r}")
    check_pages(site, base, rep, man)
    check_files(site, man, rep)
    check_news(site, rep)
    check_recordings(site, man, rep, allow_missing)
    rep.total = check_budgets(site, rep)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check a built site: completeness and budgets (design §5.4).")
    ap.add_argument("site", help="the site's folder")
    ap.add_argument("--base", default="/lfphys/")
    ap.add_argument("--allow-missing", action="store_true", help="a missing or stale recording only warns")
    a = ap.parse_args(argv)
    rep = check(Path(a.site), a.base, a.allow_missing)
    for w in rep.warns:
        print(f"WARN {w}")
    for f in rep.fails:
        print(f"FAIL {f}")
    print(f"# {len(rep.fails)} failures, {len(rep.warns)} warnings; the site is "
          f"{getattr(rep, 'total', 0) / L.MB:.1f} MB")
    return 1 if rep.fails else 0


if __name__ == "__main__":
    sys.exit(main())
