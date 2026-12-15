# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The atlases of the screens: computed points on a grid of controls (design
``lfphys/sources/explore_2026-11-14_design.md`` §1).

    python3 site/atlas.py --world s03_projectile [--atlas explore] [--out DIR]
    python3 site/atlas.py --all | --stale [--out DIR]

An atlas is the set of points of one Explore screen (its id is the screen's) or of one lab step (``<screen>.<step>``) on
the grid of its controls (``registry.atlases_of``). A point is the world's own run (``lfviz.headless.run_spec``): the
screen's preset, its ``fixed`` values and the grid values on top (a compound control's value as the parameters it sets),
the screen's seed, frames every ``frame_dt`` of world time (or ``fps`` frames per played second at the point's own
default speed) from t = 0 until the screen's stop rule (a time, an event, or counted events: EX2 §5 F1–F3), or, on an
axis screen (EX3 F-L1: ``time: "axis"``, stop ``{"frames": "all"}``), one frame at every position the world's
``axis_values()`` gives, none dropped (every frame then carries the axis's measurable, a finite number, and every
instrument of a step on it reads at every frame, not only the last). A point the world refuses (``check_params``) is ``refused`` with its text; a point that fails (an error, an exception, a check
ending ✗, a stop event not reached) fails the atlas.

Files, per world (``<out>/<world>/atlas/<atlas>/``):

* ``base.<hash8>.lfpt.gz``: gzip -9 (mtime 0) of an ``LFVREC1`` stream of one message, the screen's base header: the
  header of the default point (every control at its default), its blobs quantised by the screen's ``quantize``;
* ``p<i>.<hash8>.lfpt.gz``: the point with the flattened index ``i`` (row-major over the controls in their order, the
  last control fastest): its header as a delta against the base header (with ``$base``, the base file's sha256: a
  reader merges it only with that base), then the world's messages in order (frames at
  ``frame_dt``, the screen's dropped message types and frame blobs left out, the ``quantize`` map's blobs quantised:
  ``lfviz.headless.Packer``, ``lfviz.protocol``), then ``end {reason: "atlas"}``;
* ``atlas.<hash8>.json``, the manifest: ``{world, atlas, screen, step, atlas_version, key, version, code_hash,
  recorder_hash, seed, preset, fixed, controls: [{param, values, default, compound?, sets?}] (a compound control's
  ``param`` is its id, its ``sets`` the parameters each value sets: EX2 §5 F3), frame_dt, fps? (frames per played
  second at the world's default speed, then ``frame_dt`` is null: EX2 §5 F1), axis? ({label, unit, measurable}: an
  axis screen's, EX3 F-L1; then ``frame_dt`` is null and stop ``{"frames": "all"}``), stop, base: {file, bytes_gz,
  sha256}, points: [[file | null, bytes_gz, state]] (state 0: computed; k ≥ 1: refused, refusals[k-1]), refusals: [T],
  checks: {ok, failed, expected, info, na} (summed over the points), quant: {"<type>.<blob>": {enc, max_err,
  max_rel}}, references: {<law reference id>: {value, unit, label, how, kind}} (lab steps: one per law of the step),
  bytes_gz (base and points)}``. ``hash8`` is the first 8 hex digits of the file's sha256. The manifest holds nothing
  of the build's time or CPU, so the same spec and code give the same bytes and the same name (review R-F F7): the
  build's ``made`` and ``cpu_s`` are in the index entry.

The world's ``index.json`` lists its atlases (``atlases: [{id, screen, step, file, key, points, refused, bytes_gz,
checks, cpu_s, version, code_hash, made}]``; ``file`` relative to the world's folder). An atlas not built now keeps its
old entry only while its key is current (review F9's rule, as for recordings).

Budgets (``sitelib.BUDGET``): a point 150 kB target / 400 kB limit, an atlas 6 / 12 MB; over a limit the atlas fails;
over a target it warns (``sitelib.ACCEPTED`` with ``("<world>", "atlas:<id>")`` says why it is accepted). The world's
budget (recordings and atlases together) is ``site/record.py``'s, which calls ``build_world`` after the recordings.

Checks against the world's own declarations that need it built: the Explore screen's ``readouts`` and the lab
instruments' measurables are among the base header's ``measurables``; ``lab_reference(step, fixed, values,
reference=<id>)`` answers each law of a step (integrator D4). The builders run on the CPU (``LFPHYS_NO_GPU=1``, as in
CI: the key does not cover the device; review R-F F10).

The keys name the code that ran (review R2-F F1): every world's code is hashed before any world is imported
(``sitelib.code_signature``), the atlases are written into staging folders (``<atlas>.tmp``), and after the world's last
atlas the code is hashed again and every file of it is checked not to have changed since the script started
(``sitelib.check_unchanged``); when it changed, nothing of the world is installed, its index stays as it was and the
run reports «the code changed during the build … run again».
Exit code: 0 when every atlas was built within its hard limits, 1 otherwise.

``--jobs N`` (EX3 step I; ``site/record.py`` passes it on) computes the points of an atlas in N processes (a process
pool, ``spawn``) and packs them in the parent in the grid's order, so the files are the same bytes as with one: a point
is the world's own run for its values and seed, whichever process runs it (each process has its own caches; a world's
result never depends on what an earlier point computed). The default point, whose header is the base the others are
packed against, is one of the pool's points, submitted first (review R-W, W-3: computed alone before the pool it had
cost r01's «Switch time» atlas 24 of its 86 minutes, and every two-point atlas ran its points one after the other). The worker processes take the parent's memory limit each and
``oom_score_adj`` 1000: when the container's memory runs out the kernel ends a worker, not the builder, and the points
not yet computed are computed one by one in the parent. CI's record job uses ``--jobs 4`` (its runner's four cores):
u45's 2.5 h, r14's 2.1 h and S36's 4.4 h of CPU (the worlds' private builds, 2026-12-05) fit the job's limit.
"""

from __future__ import annotations

import time

#: when this script started, before it imported the lfviz package and the engine (``sitelib.check_unchanged``: a file
#: modified after it may not be the code that ran; review R2-F F1)
STARTED_NS = time.time_ns()

import argparse  # noqa: E402
import datetime as _dt  # noqa: E402
import hashlib  # noqa: E402
import itertools  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sitelib as L  # noqa: E402

from lfviz import headless, protocol, registry  # noqa: E402
from lfviz.i18n import T, render_in  # noqa: E402

ATLAS_DIR = "atlas"


def _log(*a):
    print(*a, file=sys.stderr, flush=True)


def grid(controls: list[dict]) -> list[tuple]:
    """Every combination of the controls' values, row-major (the last control fastest): index i is the point's."""
    return list(itertools.product(*[c["values"] for c in controls]))


def flat_index(controls: list[dict], values: dict) -> int:
    """The flattened index of a grid point (ValueError when a value is not on the grid)."""
    i = 0
    for c in controls:
        vals = c["values"]
        v = values.get(c["param"], c.get("default"))
        try:  # the same type first (True is not 1.0), then equal
            k = next((j for j, x in enumerate(vals) if type(x) is type(v) and x == v), None)
            k = next(j for j, x in enumerate(vals) if x == v) if k is None else k
        except StopIteration:
            raise ValueError(f"{c['param']} = {v!r} is not on the grid {vals}") from None
        i = i * len(vals) + k
    return i


def defaults(spec: dict) -> dict:
    return {c["param"]: c.get("default", c["values"][0]) for c in spec["controls"]}


def clock_of(spec: dict) -> dict:
    """An atlas's clock for ``headless.run_spec`` (EX2 §5 F1): ``{"frame_dt": dt}`` (world seconds between frames) or
    ``{"fps": f, "speed": None}`` (frames per played second at the world's default speed: the point's own); an axis
    screen's ``{"axis": True}`` (EX3 F-L1: the frames at the world's positions)."""
    if spec.get("axis") is not None:
        return {"axis": True}
    if spec.get("fps") is not None:
        return {"fps": float(spec["fps"]), "speed": None}
    return {"frame_dt": spec["frame_dt"]}


def params_of(spec: dict, values: dict) -> dict:
    """The values a point is run with: the atlas's ``fixed``, then the grid values, a compound control's value replaced
    by the parameters it sets (EX2 §5 F3; ValueError for a compound value off its grid)."""
    return {**spec["fixed"], **registry.expand_values(spec["controls"], values)}


def run_point(vid: str, spec: dict, values: dict, seed: int | None = None, log=_log):
    """One point run headless: (messages [(meta, blobs)], Outcome). Raises ``headless.PointRefused``,
    ``headless.RunFailed`` or ``ValueError`` (the schema refuses the values)."""
    msgs = []
    oc = headless.run_spec(vid, spec["preset"], params_of(spec, values), spec["seed"] if seed is None else seed,
                           clock_of(spec), spec["stop"], emit=lambda m, b=None: msgs.append((m, b)),
                           end_reason="atlas", label=f"{vid}/{spec['id']}", log=log)
    return msgs, oc


def base_header(spec: dict, msgs: list) -> tuple:
    """The packed base header (meta, blobs) from the default point's messages."""
    meta, blobs = next((m, b) for m, b in msgs if m.get("type") == "header")
    return headless.Packer(spec["quantize"], spec["drop"]).pack_base(meta, blobs)


def pack_point(spec: dict, msgs: list, base: tuple | None, base_sha: str | None = None) -> tuple[bytes, headless.Packer]:
    """A point's file (gzip of its packed stream) and the packer (its quantisation's errors): its header a delta against
    ``base`` naming ``base_sha`` (the base file's sha256), or a full header when ``base`` is None."""
    pk = headless.Packer(spec["quantize"], spec["drop"], base, base_sha)
    enc = [b for b in (pk.message(m, bl) for m, bl in msgs) if b is not None]
    return headless.gz(headless.stream(enc)), pk


def pack_items(spec: dict, msgs: list, base: tuple | None, base_sha: str | None = None) -> tuple[list, headless.Packer]:
    """A point's packed messages ``[(meta, blobs)]`` before encoding (``pack_point`` encodes them; the atlas's pool is
    made from them, EX2 §5 F10) and the packer."""
    pk = headless.Packer(spec["quantize"], spec["drop"], base, base_sha)
    return [x for x in (pk.packed(m, bl) for m, bl in msgs) if x is not None], pk


def encode_items(items: list) -> bytes:
    """A point's file from its packed messages (pooled blobs as ``protocol.PoolRef``)."""
    return headless.gz(headless.stream([protocol.encode(m, b) for m, b in items]))


def pack_base_file(base: tuple) -> bytes:
    return headless.gz(headless.stream([protocol.encode(*base)]))


def _merge_quant(into: dict, pk: headless.Packer):
    for k, e in pk.quant.items():
        old = into.get(k)
        if old is None:
            into[k] = dict(e)
            continue
        for f in ("max_err", "max_rel"):
            a, b = old[f], e[f]
            if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
                old[f] = [max(x, y) for x, y in zip(a, b)]
            else:
                old[f] = max(max(a) if isinstance(a, list) else a, max(b) if isinstance(b, list) else b)


def _measurables(header_meta: dict) -> set:
    return {m.get("id") for m in header_meta.get("measurables") or [] if isinstance(m, dict)}


def _screen_of(viz: dict, sid: str) -> dict:
    return next(s for s in viz.get("screens") or [] if s.get("id") == sid)


def check_declarations(viz: dict, spec: dict, header_meta: dict) -> list[str]:
    """What needs the world built (design §2.1, §2.5; EX2 §5 F4, F7; EX2b §7 F3-2): the readouts and the instruments'
    measurables in its header; the header's measurables pass ``registry._check_measurables`` (``sigma`` and ``ref``
    name other measurables of the header, the log10 rules; a ``ref_label`` is a text);
    a readout instrument's ``sigma`` names one; a ``control:`` instrument reads a control of the step (a compound one
    by its id), a parameter a compound control sets, or a fixed value."""
    have = _measurables(header_meta)
    sc = _screen_of(viz, spec["screen"])
    # the rules registry.load applies to a module-level MEASURABLES, here for the header a world builds per run
    # (sigma and ref name other measurables; log10 ones: no unit, no sigma, a log10 ref, read only by a readout
    # without sigma; EX2b §7 F3-2)
    out = registry._check_measurables(header_meta.get("measurables") or [], viz, "the header's measurables")
    for m in header_meta.get("measurables") or []:
        if not isinstance(m, dict):
            continue
        rl = m.get("ref_label")
        if rl is not None and not (isinstance(rl, str) or (isinstance(rl, dict) and "$t" in rl)):
            out.append(f"measurable {m.get('id')!r}: its ref_label is a text (a T)")
    if sc["kind"] == "explore":
        out += [f"readout {r!r} is not a measurable of the world's header ({sorted(have)})"
                for r in sc.get("readouts") or [] if r not in have]
    ax = spec.get("axis")
    if ax is not None and ax.get("measurable") not in have:  # EX3 F-L1: the slider's label reads it at every frame
        out.append(f"axis: its measurable {ax.get('measurable')!r} is not a measurable of the world's header "
                   f"({sorted(have)})")
    settable = {c["param"] for c in spec["controls"]} | {p for c in spec["controls"] for p in c.get("sets") or {}}
    for lab, step in steps_of(viz, spec):
        out += [f"step {step['id']}: readout {r!r} is not a measurable of the world's header ({sorted(have)})"
                for r in step.get("readouts") or [] if r not in have]
        sc = lab
        for iid in step["instruments"]:
            reads = sc["instruments"][iid].get("reads")
            if reads and not reads.startswith("control:") and reads not in have:
                out.append(f"instrument {iid} reads {reads!r}, not a measurable of the world's header ({sorted(have)})")
            if reads and reads.startswith("control:") and reads[8:] not in settable and reads[8:] not in spec["fixed"]:
                out.append(f"instrument {iid} reads {reads!r}: not a control, a parameter a compound control sets, or "
                           f"a fixed value of the step")
            sg = sc["instruments"][iid].get("sigma")
            if sg and sg not in have:
                out.append(f"instrument {iid}: its sigma {sg!r} is not a measurable of the world's header "
                           f"({sorted(have)})")
    return out


def steps_of(viz: dict, spec: dict) -> list[tuple[dict, dict]]:
    """The lab steps whose points an atlas holds, as ``(lab screen, step)``: a lab step's own atlas, or the steps on an
    Explore screen's atlas (``atlas: <screen>``, EX2 §5 F9)."""
    out = []
    for sc in viz.get("screens") or []:
        if sc.get("kind") != "lab":
            continue
        for st in sc["steps"]:
            if (spec.get("step") is not None and sc["id"] == spec["screen"] and st["id"] == spec["step"]) \
                    or (spec.get("step") is None and st.get("atlas") == spec["id"]):
                out.append((sc, st))
    return out


def counted(viz: dict, spec: dict) -> set:
    """The measurables a lab step's counters read (EX2 §5 F4): each frame's value must be a whole number or None."""
    return {sc["instruments"][iid].get("reads") for sc, step in steps_of(viz, spec) for iid in step["instruments"]
            if sc["instruments"][iid].get("kind") == "counter"}


def not_counts(msgs: list, names: set) -> list[str]:
    """The counted measurables whose value in a frame is not a whole number ≥ 0 (``counted``)."""
    bad = set()
    for m, _b in msgs:
        if m.get("type") != "frame" or not names:
            continue
        meas = m.get("meas") or {}
        for k in names:
            v = meas.get(k)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
                                  or v < 0 or v != int(v)):  # NaN, ±inf: not a count (review R2-F F4)
                bad.add(k)
    return sorted(bad)


def unread(viz: dict, spec: dict, msgs: list) -> list[str]:
    """The instruments of the atlas's lab steps that have nothing to read at a point's end (RULES §10: «Every instrument
    of a step reads on every point of its atlas»: «Measure» refuses the whole row when one has nothing; review R2-F F5
    (a): only the player knew): an instrument reading a measurable needs its value (and its ``sigma``'s) in the last
    frame and, with ``event``, that event by then; a ``control:`` or ``manual`` instrument always reads. A null whose
    reason the frame carries (``meas_note``: a meter's «OL», EX3 step I) is what the bench shows, not nothing: «Measure»
    says the reason. On an axis atlas (EX3 F-L1) every frame is a place to measure at: every frame is checked, not only
    the last."""
    frames = [m for m, _b in msgs if m.get("type") == "frame"]
    if not frames:
        return []
    out = []
    for f in (frames if spec.get("axis") is not None else frames[-1:]):
        for x in _unread_at(viz, spec, msgs, f):
            if x not in out:
                out.append(x)
    return out


def axis_problems(spec: dict, msgs: list) -> list[str]:
    """An axis point's frames (EX3 F-L1): each carries the axis's measurable as a finite number (the slider's label and
    an instrument read it at every frame)."""
    ax = spec.get("axis")
    if ax is None:
        return []
    bad = [m.get("t") for m, _b in msgs if m.get("type") == "frame"
           and not _finite((m.get("meas") or {}).get(ax["measurable"]))]
    return [f"the axis's measurable {ax['measurable']!r} is not a finite number at the frames t = {bad[:5]}"] if bad else []


def _finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _unread_at(viz: dict, spec: dict, msgs: list, last: dict) -> list[str]:
    """``unread`` at one frame."""
    meas, t_end = last.get("meas") or {}, last.get("t", 0.0)
    notes = last.get("meas_note") or {}  # a null with its reason is a reading the bench gives (a meter's «OL»; EX3 I)
    events = {k for m, _b in msgs if m.get("type") == "event" and m.get("t", 0.0) <= t_end + 1e-12 * abs(t_end)
              for k in (m.get("kind"), m.get("name")) if k}
    out = []
    for sc, step in steps_of(viz, spec):
        for iid in step["instruments"]:
            d = sc["instruments"][iid]
            src = str(d.get("reads") or "")
            if d.get("manual") or not src or src.startswith("control:"):
                continue
            why = [f"{src} is null" for _ in [0] if meas.get(src) is None and not notes.get(src)] \
                + [f"its sigma {d['sigma']} is null" for _ in [0] if d.get("sigma") and meas.get(d["sigma"]) is None
                   and not (meas.get(src) is None and notes.get(src))] \
                + [f"its event {d['event']!r} has not happened" for _ in [0] if d.get("event") and d["event"] not in events]
            if why:
                at = f"at t = {t_end:g}" if spec.get("axis") is not None else "at the point's end"
                out.append(f"step {step['id']}: instrument {iid} has nothing to read {at} ({'; '.join(why)})")
    return out


def event_frame_is_last(msgs: list, oc) -> bool:
    """Whether a point stopped by an event ends on the stop event's own frame (review R2-F F3: a cursor a rounding short
    of the last frame then reads the frame before the event; ``headless.run_spec`` makes one more frame, this checks
    it): fewer than two frames at or after the stop event's time."""
    if oc.stop_event_t is None:
        return False
    te = oc.stop_event_t - 1e-12 * max(1.0, abs(oc.stop_event_t))
    return sum(1 for m, _b in msgs if m.get("type") == "frame" and m.get("t", 0.0) >= te) < 2


def reference(viz: dict, spec: dict, params: dict, ref_id: str) -> dict:
    """The reference of one law of a lab step, computed by the world (``Simulation.lab_reference(step_id, fixed, values,
    reference)``, design §2.3, integrator D4): ``values`` the grid's values of each control (a compound control's by its
    id, and the lists of the parameters it sets). On an Explore screen's atlas a step's law is ``<step>/<law>`` (EX2 §5
    F9)."""
    grid = {c["param"]: list(c["values"]) for c in spec["controls"]}
    for c in spec["controls"]:  # a compound control: its id's values and the values it sets (EX2 §5 F3)
        grid.update({p: list(v) for p, v in (c.get("sets") or {}).items()})
    step, law = ref_id.split("/", 1) if "/" in ref_id else (spec["step"], ref_id)  # a step on an Explore's atlas (F9)
    ref = viz["simulation"].lab_reference(step, dict(params), grid, reference=law)
    if not isinstance(ref, dict) or not isinstance(ref.get("value"), (int, float)) or isinstance(ref["value"], bool):
        raise ValueError(f"lab_reference({step!r}, reference={law!r}) gave {ref!r}: "  # the step of a shared atlas
                         f"{{value, unit, label, how, kind}}")  # too (review R2-F F9: it named None)
    return protocol.clean(ref)


def _manifest_control(c: dict) -> dict:
    """A control in the manifest: its key (``param``: a parameter, or a compound control's id), grid and default; a
    compound control also the parameters it sets (EX2 §5 F3: «the manifest records the sets»)."""
    out = {"param": c["param"], "values": c["values"], "default": c.get("default")}
    if c.get("sets") is not None:
        out.update(compound=True, sets=c["sets"])
    return out


def _staged(out: Path, vid: str, aid: str) -> Path:
    """The folder an atlas is written into before it is installed (``build_world``)."""
    return Path(out) / vid / ATLAS_DIR / f"{aid}.tmp"


def _pool_init():
    """A point process of ``--jobs``: the CPU (the key does not cover the device) and first to go when memory runs out."""
    os.environ["LFPHYS_NO_GPU"] = "1"
    try:
        with open("/proc/self/oom_score_adj", "w") as f:
            f.write("1000")
    except OSError:
        pass


def _pool_point(vid: str, spec: dict, values: dict) -> tuple:
    """One point in a worker process: ("ok", messages, outcome), ("refused", text, hint), ("failed", text, checks) or
    ("value", text): the exceptions of ``run_point`` as data (their own pickling loses their fields)."""
    try:
        msgs, oc = run_point(vid, spec, values)
        return ("ok", msgs, oc)
    except headless.PointRefused as e:
        return ("refused", e.text, e.hint)
    except headless.RunFailed as e:
        return ("failed", e.args[0] if e.args else str(e), e.checks)
    except ValueError as e:
        return ("value", str(e))


class _Points:
    """The points of an atlas, computed in ``jobs`` processes (or here, one by one), taken in the grid's order by
    ``get(i, values)``, which returns (messages, outcome) or raises as ``run_point`` does. A pool that breaks (a worker
    killed: the kernel's choice when memory runs out) or a worker that runs out of memory itself (a ``MemoryError`` under
    its hard limit) is replaced by one of half as many processes for the points not yet done, down to one process: then
    they are computed here, after the pool has stopped (EX3 step I: R14's geometry points take ~8 GB each, and
    eight of them did not fit). The files are the same bytes in every case."""

    def __init__(self, vid: str, spec: dict, todo: list[tuple[int, dict]], jobs: int, log=_log,
                 first: int | None = None):
        self.vid, self.spec, self.log, self.futs, self.ex = vid, spec, log, {}, None
        self.todo = dict(todo)
        self.workers = min(jobs, len(todo)) if jobs > 1 and len(todo) > 1 else 1
        if self.workers > 1:
            # ``first`` (the default point, whose header is the base) is submitted first: the parent waits for it
            # while the other workers compute the rest (review R-W, W-3)
            order = sorted(self.todo)
            if first in self.todo:
                order = [first] + [i for i in order if i != first]
            self._start(order)

    def _pool(self, n: int):
        import multiprocessing as mp  # noqa: PLC0415
        from concurrent.futures import ProcessPoolExecutor  # noqa: PLC0415
        return ProcessPoolExecutor(max_workers=n, mp_context=mp.get_context("spawn"), initializer=_pool_init)

    def _start(self, ids: list[int]):
        self.ex = self._pool(self.workers)
        self.futs.update({i: self.ex.submit(_pool_point, self.vid, self.spec, self.todo[i]) for i in ids})

    def _shrink(self, i: int, e: Exception):
        """The pool broke at point ``i`` (or a worker ran out of memory there): the pool is shut down first (the points
        running finish, those waiting are cancelled), then the points it did not finish go to a pool of half as many
        processes. Shutting down first keeps this process from computing a point while the pool still runs (CI run of
        f45b972: a worker's MemoryError sent its point here beside two workers of ~8 GB, and this process ran out)."""
        if self.ex is not None:
            self.ex.shutdown(wait=True, cancel_futures=True)
            self.ex = None
        lost = sorted(j for j, f in self.futs.items() if not f.done() or f.cancelled() or f.exception() is not None)
        for j in lost:
            del self.futs[j]
        self.workers //= 2
        where = f"a pool of {self.workers} processes" if self.workers > 1 else "this process, one by one"
        self.log(f"  {self.vid}/{self.spec['id']}: the pool broke at point p{i} ({type(e).__name__}); "
                 f"its {len(lost)} unfinished points go to {where}")
        if self.workers > 1 and lost:
            self._start(lost)

    def get(self, i: int, values: dict):
        from concurrent.futures.process import BrokenProcessPool  # noqa: PLC0415
        res = None
        while (fut := self.futs.pop(i, None)) is not None:
            try:
                res = fut.result()
            except (BrokenProcessPool, MemoryError) as e:
                if self.ex is not None:  # every unfinished future is of the current pool: a smaller one takes them
                    self.futs[i] = fut
                    self._shrink(i, e)
                    continue
                self.log(f"  {self.vid}/{self.spec['id']}: point p{i} in a worker failed ({type(e).__name__}: {e}); "
                         f"computed here")
            except Exception as e:  # noqa: BLE001 - a worker ended otherwise: its point is computed here
                self.log(f"  {self.vid}/{self.spec['id']}: point p{i} in a worker failed ({type(e).__name__}: {e}); "
                         f"computed here")
            break
        if res is None:
            return run_point(self.vid, self.spec, values, log=self.log)
        if res[0] == "ok":
            return res[1], res[2]
        if res[0] == "refused":
            raise headless.PointRefused(res[1], res[2])
        if res[0] == "failed":
            raise headless.RunFailed(res[1], res[2])
        raise ValueError(res[1])

    def close(self):
        if self.ex is not None:
            for f in self.futs.values():
                f.cancel()
            self.ex.shutdown(wait=True, cancel_futures=True)
            self.ex = None


def build_atlas(vid: str, spec: dict, out: Path, plan_entry: dict, log=_log, jobs: int = 1
                ) -> tuple[dict | None, list[str], list[str]]:
    """Compute one atlas and write it into its staging folder (``_staged``; ``build_world`` installs it). Returns (its
    index entry or None when it failed, problems, warnings). ``jobs`` > 1: the points in that many processes (the
    module's docstring), the files the same bytes."""
    viz = registry.load(vid)
    where = f"{vid}/{spec['id']}"
    problems, warns = [], []
    pts = grid(spec["controls"])
    params = [c["param"] for c in spec["controls"]]
    dflt = defaults(spec)
    i_def = flat_index(spec["controls"], dflt)
    log(f"{where}: {len(pts)} points ({' × '.join(str(len(c['values'])) for c in spec['controls'])}), "
        f"default p{i_def}")
    pt_t, pt_l = L.BUDGET["point"]
    at_t, at_l = L.BUDGET["atlas"]
    cpu = 0.0
    # every point, the default too, in the pool (``_Points``): the default is submitted first and taken here first, its
    # header is the base the other points are packed against; with one process it is computed here first, as before
    # (review R-W, W-3: the default point alone before the pool cost r01's «Switch time» 24 of its 86 minutes)
    points = _Points(vid, spec, [(i, dict(zip(params, combo))) for i, combo in enumerate(pts)], jobs, log, first=i_def)
    try:
        try:
            msgs0, oc0 = points.get(i_def, dflt)
        except headless.PointRefused as e:
            return None, [f"{where}: the default point {dflt} is refused by the world: {e}"], warns
        except (headless.RunFailed, ValueError) as e:
            return None, [f"{where}: the default point {dflt} failed: {e}"], warns
        try:
            base = base_header(spec, msgs0)
        except ValueError as e:  # a blob the quantisation refuses (±inf)
            return None, [f"{where}: the default point's header cannot be packed: {e}"], warns
        base_gz = pack_base_file(base)
        bsha = hashlib.sha256(base_gz).hexdigest()
        problems += [f"{where}: {x}" for x in check_declarations(viz, spec, base[0])]
        refs = {}
        for ref_id in spec.get("laws") or []:
            try:
                refs[ref_id] = reference(viz, spec, headless.resolve(viz, spec["preset"], spec["fixed"]), ref_id)
            except Exception as e:  # noqa: BLE001 - the world gave no reference: the step cannot be checked
                problems.append(f"{where}: lab_reference({ref_id!r}) failed: {type(e).__name__}: {e}")
        counts = counted(viz, spec)
        packed: dict = {}  # point index -> its packed messages, kept until the pool is made (EX2 §5 F10)
        files: dict[str, bytes] = {}
        entries, refusals, rkeys = [], [], {}
        checks = {"ok": 0, "failed": 0, "expected": 0, "info": 0, "na": 0}
        quant: dict = {}
        t0 = time.monotonic()
        for i, combo in enumerate(pts):
            values = dict(zip(params, combo))
            try:
                if i == i_def:
                    msgs, oc = msgs0, oc0
                else:
                    msgs, oc = points.get(i, values)
            except headless.PointRefused as e:
                owner = T("{text}. What to change: {hint}", text=e.text, hint=e.hint) if e.hint else e.text
                k = json.dumps(protocol.clean(owner), sort_keys=True, ensure_ascii=False)
                if k not in rkeys:
                    refusals.append(owner)
                    rkeys[k] = len(refusals)
                entries.append([None, 0, rkeys[k]])
                continue
            except (headless.RunFailed, ValueError) as e:
                problems.append(f"{where}: point p{i} {values}: {e}")
                entries.append([None, 0, 0])
                continue
            cpu += oc.cpu_s
            if event_frame_is_last(msgs, oc):
                problems.append(f"{where}: point p{i} {values}: its last frame is the stop event's own (R2-F F3)")
            problems += [f"{where}: point p{i} {values}: {x}" for x in unread(viz, spec, msgs) + axis_problems(spec, msgs)]
            bad_counts = not_counts(msgs, counts)
            if bad_counts:
                problems.append(f"{where}: point p{i} {values}: a counter reads {bad_counts}, not whole numbers ≥ 0")
            for st, n in oc.check_counts().items():
                checks[st] = checks.get(st, 0) + n
            try:
                items, pk = pack_items(spec, msgs, base, bsha)
                for _m, bl in items:  # the quantisation's refusals (±inf) are raised when a blob is stored
                    for arr in bl.values():
                        protocol.stored(arr)
            except ValueError as e:  # a blob the quantisation refuses (±inf)
                problems.append(f"{where}: point p{i} {values} cannot be packed: {e}")
                entries.append([None, 0, 0])
                continue
            _merge_quant(quant, pk)
            packed[i] = items
            entries.append(None)  # filled once the pool is known
            if time.monotonic() - t0 > 60:
                t0 = time.monotonic()
                log(f"  {where}: point {i + 1} of {len(pts)}")
    finally:
        points.close()
    # the pool (EX2 §5 F10): a blob stored by two or more points is kept once; the points name it
    order = [i for i in range(len(pts)) if i in packed]
    pooled, pool = headless.pool_points([packed[i] for i in order])
    for i, items in zip(order, pooled):
        data = encode_items(items)
        sha = hashlib.sha256(data).hexdigest()
        name = f"p{i}.{sha[:8]}.lfpt.gz"
        files[name] = data
        entries[i] = [name, len(data), 0]
        if len(data) > pt_l:
            problems.append(f"{where}: point p{i} {dict(zip(params, pts[i]))} is {len(data) / 1e3:.0f} kB, over the "
                            f"hard limit of {pt_l / 1e3:.0f} kB: a coarser display grid, more quantisation or fewer "
                            f"frames")
        elif len(data) > pt_t and not L.accepted(vid, f"atlas:{spec['id']}"):
            warns.append(f"{where}: point p{i} is {len(data) / 1e3:.0f} kB, over the target of {pt_t / 1e3:.0f} kB")
    pool_gz = headless.pool_file(pool) if pool else None
    pool_sha = hashlib.sha256(pool_gz).hexdigest() if pool_gz else None
    pool_name = f"pool.{pool_sha[:8]}.lfpt.gz" if pool_gz else None
    base_name = f"base.{bsha[:8]}.lfpt.gz"
    total = len(base_gz) + sum(len(d) for d in files.values()) + (len(pool_gz) if pool_gz else 0)
    if total > at_l:
        problems.append(f"{where}: {total / L.MB:.2f} MB for the atlas is over the hard limit of {at_l / L.MB:.0f} MB")
    elif total > at_t:
        why = L.accepted(vid, f"atlas:{spec['id']}")
        warns.append(f"{where}: {total / L.MB:.2f} MB is over the atlas's target of {at_t / L.MB:.0f} MB"
                     + (f" (accepted: {why})" if why else ""))
    if checks.get("failed"):
        problems.append(f"{where}: {checks['failed']} check(s) end failed")
    if problems:
        return None, problems, warns
    made = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    manifest = {"world": vid, "atlas": spec["id"], "screen": spec["screen"], "step": spec["step"],
                "atlas_version": L.ATLAS_VERSION, "key": plan_entry["key"], "version": viz.get("version", ""),
                "code_hash": plan_entry["code_hash"], "recorder_hash": plan_entry["recorder_hash"],
                "seed": spec["seed"], "preset": spec["preset"], "fixed": spec["fixed"],
                "controls": [_manifest_control(c) for c in spec["controls"]],
                "frame_dt": spec["frame_dt"], **({"fps": spec["fps"]} if spec.get("fps") is not None else {}),
                **({"axis": spec["axis"]} if spec.get("axis") is not None else {}),
                "stop": spec["stop"],
                "base": {"file": base_name, "bytes_gz": len(base_gz), "sha256": bsha},
                **({"pool": {"file": pool_name, "bytes_gz": len(pool_gz), "sha256": pool_sha}} if pool_gz else {}),
                "points": entries, "refusals": refusals, "checks": checks, "quant": quant, "references": refs,
                "bytes_gz": total}
    text = json.dumps(protocol.clean(manifest), ensure_ascii=False, separators=(",", ":")) + "\n"
    msha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    man_name = f"atlas.{msha[:8]}.json"
    tmp = _staged(out, vid, spec["id"])  # installed by build_world once the code is known unchanged (R2-F F1)
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    for name, data in files.items():
        (tmp / name).write_bytes(data)
    (tmp / base_name).write_bytes(base_gz)
    if pool_gz:
        (tmp / pool_name).write_bytes(pool_gz)
    (tmp / man_name).write_text(text, encoding="utf-8")
    n_ref = sum(1 for e in entries if e[2])
    log(f"{where}: {len(entries) - n_ref} points, {n_ref} refused, {total / 1e3:.0f} kB gzip "
        f"(largest point {max([len(d) for d in files.values()] or [0]) / 1e3:.1f} kB), cpu {cpu:.1f} s")
    entry = {"id": spec["id"], "screen": spec["screen"], "step": spec["step"],
             "file": f"{ATLAS_DIR}/{spec['id']}/{man_name}", "key": plan_entry["key"], "points": len(entries) - n_ref,
             "refused": n_ref, "bytes_gz": total, "checks": checks, "cpu_s": round(cpu, 1),
             "version": viz.get("version", ""), "code_hash": plan_entry["code_hash"], "made": made}
    return entry, [], warns


def build_world(vid: str, out: Path, only: list[str] | None = None, log=_log, sig0: tuple | None = None,
                since_ns: int | None = None, jobs: int = 1) -> tuple[list[dict], list[str], list[str]]:
    """Build a world's atlases (all, or those named in ``only``); old entries of the atlases not built now are kept
    while their key is current. Returns (the index's ``atlases`` entries in the registry's order, problems, warnings).
    The index itself is written by the caller (``write_atlases`` or ``site/record.py``).

    The keys are those of ``sig0`` (``sitelib.code_signature``: the code before the world was imported; taken now when
    None). After the world's last atlas the code is compared with it (``sitelib.check_unchanged``, with ``since_ns`` the
    time the builder started): when it changed, nothing built now is installed, the folder is left as it was and
    ``sitelib.CodeChanged`` is raised (review R2-F F1: output of the old code under the new code's key)."""
    sig0 = L.code_signature(vid) if sig0 is None else tuple(sig0)
    plan = L.planned_world(vid, code=sig0[0], recorder=sig0[1])
    old = {e.get("id"): e for e in (L.read_index(out, vid) or {}).get("atlases") or []}
    viz = registry.load(vid)
    specs = {a["id"]: a for a in registry.atlases_of(viz)}
    entries, problems, warns, built = [], [], [], []
    try:
        for pa in plan["atlases"]:
            aid = pa["id"]
            if only is None or aid in only:
                e, probs, w = build_atlas(vid, specs[aid], out, {**pa, "code_hash": plan["code_hash"],
                                                                "recorder_hash": plan["recorder_hash"]}, log, jobs)
                problems += probs
                warns += w
                if e is not None:
                    entries.append(e)
                    built.append(aid)
                    continue
            prev = old.get(aid)
            if prev and prev.get("key") == pa["key"] and L.atlas_files_ok(out, vid, prev):  # R2-F F7: every file
                entries.append(prev)
            elif prev:
                log(f"  {vid}/{aid}: its old atlas is stale or incomplete (key {prev.get('key')}, now {pa['key']}): "
                    f"dropped")
        L.check_unchanged(vid, sig0, since_ns)
    except BaseException:
        for aid in built:
            shutil.rmtree(_staged(out, vid, aid), ignore_errors=True)
        raise
    for aid in built:
        folder = Path(out) / vid / ATLAS_DIR / aid
        if folder.exists():
            shutil.rmtree(folder)
        os.replace(_staged(out, vid, aid), folder)
    keep = {e["id"] for e in entries}
    adir = Path(out) / vid / ATLAS_DIR
    for d in sorted(adir.iterdir()) if adir.is_dir() else []:  # atlases the registry no longer asks for, or failed
        if d.is_dir() and d.name not in keep:
            shutil.rmtree(d)
    return entries, problems, warns


def write_atlases(out: Path, vid: str, entries: list[dict]):
    """Put a world's atlases into its ``index.json`` (its recordings kept as they are)."""
    idx = L.read_index(out, vid)
    if idx is None:
        plan = L.planned_world(vid)
        idx = {"world": vid, "version": plan["version"], "recorder": L.RECORDER_VERSION,
               "recorder_hash": plan["recorder_hash"], "code_hash": plan["code_hash"], "made": "", "recordings": []}
    idx["atlases"] = entries
    L.write_index(out, vid, idx)


def jobs_arg(x: str) -> int:
    """``--jobs``: a whole number ≥ 1, or «auto» (the CPUs this process may use)."""
    if x == "auto":
        try:
            return max(1, len(os.sched_getaffinity(0)))
        except AttributeError:
            return max(1, os.cpu_count() or 1)
    n = int(x)
    if n < 1:
        raise argparse.ArgumentTypeError("--jobs is a whole number ≥ 1 or auto")
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the atlases of the screens (design of 2026-11-14 §1).")
    ap.add_argument("--world", action="append", default=[], help="a world id (repeatable; an old id works too)")
    ap.add_argument("--atlas", action="append", default=[], help="only this atlas id of the world(s) (repeatable)")
    ap.add_argument("--all", action="store_true", help="every world that has screens")
    ap.add_argument("--stale", action="store_true", help="the worlds whose atlases are missing or stale")
    ap.add_argument("--out", default=str(L.RECORDINGS), help="the recordings folder (default visualizations/recordings)")
    ap.add_argument("--jobs", type=jobs_arg, default=1, help="points computed in this many processes (or «auto»: one "
                                                            "per CPU); the files are the same bytes")
    a = ap.parse_args(argv)
    os.environ["LFPHYS_NO_GPU"] = "1"  # the CPU, as in CI: an atlas's key does not cover the device (review R-F F10)
    out = Path(a.out)
    # every world's code hashed before any world is imported (review R2-F F1): the keys name the code that runs
    cand = [registry.resolve(w) for w in a.world] + (registry.viz_ids() if a.all or a.stale else [])
    sigs = {}
    for w in dict.fromkeys(cand):
        try:
            sigs[w] = L.code_signature(w)
        except KeyError:  # no such world: refused below
            pass
    have = [w for w in L.demo_worlds() if registry.atlases_of(registry.load(w))]
    worlds = [registry.resolve(w) for w in a.world]
    if a.all:
        worlds += have
    if a.stale:
        worlds += [w for w in have if set(L.atlas_status(out, L.planned_world(w, *sigs[w])).values()) - {"present"}]
    worlds = list(dict.fromkeys(worlds))
    bad = [w for w in worlds if w not in have]
    if bad:
        _log(f"no atlases (or no such world): {bad}")
        return 2
    problems = []
    for w in worlds:
        try:
            entries, probs, warns = build_world(w, out, a.atlas or None, sig0=sigs[w], since_ns=STARTED_NS, jobs=a.jobs)
        except L.CodeChanged as e:  # nothing of the world kept, its index as it was
            problems.append(str(e))
            continue
        write_atlases(out, w, entries)
        problems += probs
        for x in warns:
            _log(f"WARN {x}")
    for p in problems:
        _log(f"PROBLEM: {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
