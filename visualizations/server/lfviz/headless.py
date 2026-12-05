# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A world run headless, on a frame clock of its own, and its messages packed (design
``lfphys/sources/explore_2026-11-14_design.md`` §1.2, §1.3): the one runner of the site's recordings
(``site/record.py``), of the atlases' points (``site/atlas.py``) and of the server's live points
(``lfviz.atlas_live``).

``run_spec(viz_id, base, values, seed, clock, stop, script, emit)`` resolves the preset ``base`` and ``values`` through
the world's schema, asks ``check_params`` and ``estimate_bytes``, builds ``viz["simulation"]`` and drives
``lfviz.sim.Runner`` with no wall-time budget, so that the result does not depend on the speed of the CPU. A ``Refusal``
from ``check_params``, from the memory estimate, from the world's constructor or from its first showing is
``PointRefused``: the world refuses these values, not a failure (integrator D14; review R-F F4: u32 refuses d ≤ a in its
constructor). It drops what serves only the resumption of a live run (``DROP``) and
strips the frames' timing fields (``FRAME_TIMING``): the same spec and code give the same messages (integrator D6).

* ``clock``: ``{"fps": f, "speed": s | None}`` (the recordings, and an atlas that takes frames per played second, EX2
  §5 F1: one frame every ``speed / fps`` of world time, the speed changed by a script's ``speed`` command, ``s`` None for
  the world's default; with a ``world_s`` or event stop the last frame is at the stop time) or ``{"frame_dt": dt}``
  (the atlases: a frame at every multiple of ``dt`` of world time, the last one at the stop time);
* ``stop``: ``{"seconds": s}`` (exactly ``round(s × fps)`` frames), ``{"world_s": t}`` (until the world time ``t``),
  ``{"events": {kind: n, …}, "after_s": a, "max_world_s": m}`` (EX2 §5 F2: until ``a`` world seconds after the first
  ``kind`` that has occurred ``n`` times, an ``event`` message counting for each of the keys its ``kind`` or ``name``
  is; a run that reaches ``m`` first fails) or its shorthand ``{"event": kind, "after_s": a, "max_world_s": m}``
  (``{"events": {kind: 1}}``). The stop event's frame is never the last: when the stop moment (the event + ``a``) falls
  within the event's own frame, one more frame is made a full frame step later (review R2-F F3: a player's cursor a
  rounding short of the last frame then still reads the event; the 10⁻¹² tolerance of ``frameIndexAt`` did not cover
  the shared clock's rounding, ~10⁻¹⁶ of the clock, at a clock ≳ 4 500 times the point's time);
* ``clock`` ``{"axis": True}`` with ``stop`` ``{"frames": "all"}`` (EX3 F-L1: an axis screen's point): the frames are
  positions, not times. The world built for the point gives them, ``axis_values()`` → a strictly increasing list of
  finite numbers (its own coordinate along the axis); frame k is made after ``advance(z_k)``, which moves the world's
  screen to z_k and sets its ``t`` to z_k (the frame's ``t``; called directly, in one step, also when z_k is below the
  world's start). A world without ``axis_values``, an empty or unordered list, or an ``advance`` that leaves ``t``
  elsewhere fails the run; no script or caption is applied. Every position is a place of its own: a check that is ✗
  at any position fails the run (in time only a check's last state counts);
* ``script``: ``[{"at", "cmd", "args"}]`` applied at their frame (``round(at × fps)``, or ``round(at / dt)``) before the
  frame is drawn; ``captions`` (recordings, design §2.2): an accumulative ``caption {t, text, n, at, hold?}`` at its
  frame, after the script's commands of that frame;
* ``emit(meta, blobs)``: every kept message, in order, as the world emitted it (the caller encodes or packs it).

A run **fails** (``RunFailed``) on an error message or an exception of the world, a world not built, a stop event not
reached, and a check whose last state is ✗ (``check_state``: a check marked ``expected`` is a ✗ on purpose and does
not fail; ``RunFailed.checks`` then holds the failing checks' labels, so that a live point can say which). It returns an
``Outcome`` (frames, worlds, the checks' last states, the CPU time, the stop time).

``Packer`` packs messages for a point file or a quantised recording: it drops the message types and blobs a screen
does not draw (``drop.types``, ``drop.frame_blobs`` and, EX2 §5 F8, ``drop.blobs`` of any message type), quantises
the blobs of a ``quantize`` map (``protocol.quantize``; an image by ``rgb6`` or ``rgb6sqrt``, EX3 F-L3:
``quantize_image``; the largest error per blob is measured) and writes a header as a delta against the screen's base
header:

    {"type": "header", "t", "$delta": true, "$base": <sha256 of the base file>?, <the top-level keys whose JSON differs
     from the base header>, "$drop": [keys of the base header this header lacks]?, "$drop_blobs": [base blobs it lacks]?}

with only the header blobs whose stored bytes (or ``q``) differ from the base's. ``$base`` (the hex sha256 of the base
header's file, ``base.<hash8>.lfpt.gz``, as the manifest's ``base.sha256`` gives it) names the base the delta was made
against: a reader merges only with that base (review R-F F2: a live point merged with a stale local base showed another
code's header). A reader rebuilds the header as ``{...base, ...delta}`` without the ``$``-keys and the dropped keys (a
top-level key is replaced whole, not merged), and its blobs as the base's blobs overridden by the delta's
(``merge_header``).
"""

from __future__ import annotations

import gzip
import json
import queue
import time
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from . import limits, protocol, registry
from .errors import Refusal
from .i18n import join, render_in

#: messages that serve only the resumption of a live run, and what a worker never records (design §4.1 of the start page)
DROP = {"checkpoint", "command", "resumed", "record_segment", "busy", "scene_export"}
#: what the runner adds to a frame from the wall clock or the CPU: never in a recording or a point (integrator D6)
FRAME_TIMING = ("cpu_ms", "speed_actual")


class RunFailed(Exception):
    """A headless run that must not be shipped: what failed, in English for the build's log. ``checks``: the labels
    (``T``) of the checks whose last state is ✗, when that is why it failed (else empty)."""

    def __init__(self, text: str, checks: list | None = None):
        super().__init__(text)
        self.checks = list(checks or [])


class PointRefused(Exception):
    """The world refuses these parameters (``check_params`` raised): not a failure. ``text`` and ``hint`` are the
    refusal's texts (``T``)."""

    def __init__(self, text, hint=None):
        self.text, self.hint = text, hint
        super().__init__(render_in(text) if text is not None else "refused")


def check_state(c: dict) -> str:
    """A check's state as the player draws it (``player.js checkState``): info, ok, failed, expected (a ✗ on purpose) or
    na (no reference)."""
    if c.get("info"):
        return "info"
    ok = None
    if c.get("ok") is True or c.get("ok") is False:
        ok = c["ok"]
    elif c.get("ref") is not None and c.get("rel") is not None:
        try:
            ok = abs(float(c["rel"])) <= max(float(c.get("tol") or 1e-9), 1e-12)
        except (TypeError, ValueError):
            ok = None
    if ok is None:
        return "na"
    return "ok" if ok else ("expected" if c.get("expected") else "failed")


@dataclass
class Outcome:
    frames: int = 0
    worlds: int = 0
    checks: dict = field(default_factory=dict)  # (world, check id) -> its last state (check_state)
    flips: list = field(default_factory=list)  # (world, id, t) where a check was ✗ before its last state
    failed_at: list = field(default_factory=list)  # (world, id, t) of every check message that is ✗ (EX3 F-L1)
    errors: list = field(default_factory=list)  # the texts of the world's error messages
    cpu_s: float = 0.0
    t_end: float = 0.0
    stop_event_t: float | None = None  # the world time of the stop event (an event stop rule)
    stop_event: str | None = None  # the key of the stop rule's events that reached its count first
    counts: dict = field(default_factory=dict)  # the stop rule's events counted so far, by key
    labels: dict = field(default_factory=dict)  # (world, check id) -> the check's label (a T) or its id

    def check_counts(self) -> dict:
        out = {"ok": 0, "failed": 0, "expected": 0, "info": 0, "na": 0}
        for st in self.checks.values():
            out[st] = out.get(st, 0) + 1
        return out


def resolve(viz: dict, base: str | None, values: dict | None) -> dict:
    """The world's parameters for a preset and values (ValueError naming every problem the schema finds)."""
    params, errs = viz["schema"].resolve(base, dict(values or {}))
    if errs:
        raise ValueError(join(errs, "; "))
    return params


def refusal(viz: dict, params: dict) -> PointRefused | None:
    """The world's refusal of these parameters (``Simulation.check_params``), or None."""
    try:
        viz["simulation"].check_params(params)
    except Refusal as e:
        return PointRefused(e.text, e.hint)
    except ValueError as e:  # ``ValueError(T(...))``: a plain refusal
        return PointRefused(e.args[0] if e.args else str(e))
    return None


def run_spec(viz_id: str, base: str | None, values: dict | None, seed: int, clock: dict, stop: dict,
             script: list | None = None, emit: Callable | None = None, *, captions: list | None = None,
             end_reason: str = "recording", label: str = "", log: Callable | None = None) -> Outcome:
    """Run a world headless (the module's docstring). Raises ``PointRefused`` (the world refuses the parameters),
    ``ValueError`` (the schema refuses them) or ``RunFailed``."""
    from .sim import Runner  # noqa: PLC0415 - the runner imports the engine's registry lazily
    viz = registry.load(viz_id)
    label = label or viz_id
    out = Outcome()
    seed = int(seed if seed is not None else 1)

    def keep(meta, blobs=None):
        typ = meta.get("type")
        if typ in DROP:
            return
        if typ == "frame":  # no wall-clock or CPU time (D6)
            meta = {k: v for k, v in meta.items() if k not in FRAME_TIMING}
            out.frames += 1
        elif typ == "header":
            out.worlds += 1
        elif typ == "error":
            out.errors.append(meta.get("text"))
        elif typ == "check" and meta.get("id") is not None:
            key = (out.worlds, str(meta["id"]))
            if out.checks.get(key) == "failed":
                out.flips.append((*key, meta.get("t")))
            out.checks[key] = check_state(meta)
            out.labels[key] = meta.get("label") or str(meta["id"])
            if out.checks[key] == "failed":
                out.failed_at.append((*key, meta.get("t")))
        elif typ == "event" and want and out.stop_event_t is None:
            for key in [k for k in want if k in (meta.get("kind"), meta.get("name"))]:  # once for each of its keys
                out.counts[key] = out.counts.get(key, 0) + 1
                if out.counts[key] >= want[key] and out.stop_event_t is None:
                    out.stop_event_t, out.stop_event = float(meta.get("t", 0.0)), key
        if emit is not None:
            emit(meta, blobs)

    want = registry.stop_events(stop)  # {kind or name: n} of an event stop rule (EX2 §5 F2), else empty
    stop_event = bool(want) or None
    try:  # the devices of the engine's kernels, as a worker configures them (LFPHYS_NO_GPU=1: the CPU); the kernels
        # this process ran for an earlier run are forgotten, so the header names this run's own (review F1)
        from lfphys.core import backend as _backend
        _backend.reset_used()
        notes = _backend.configure({})
    except Exception:  # noqa: BLE001 - the engine without the backend
        notes = []

    def make_world(pr, vals, sd):
        p = resolve(viz, pr, vals)
        limits.check_estimate(viz["simulation"], p)
        return viz["simulation"](p, seed if sd in (None, "") else int(sd), keep), {"preset": pr}

    params = resolve(viz, base, values)
    refused = refusal(viz, params)
    if refused is not None:
        raise refused
    try:  # the world's own refusals while it is estimated and built are refusals too (D14)
        limits.check_estimate(viz["simulation"], params)
    except Refusal as e:
        raise PointRefused(e.text, e.hint) from None

    axis = bool(clock.get("axis"))
    if axis and (stop != registry.AXIS_STOP or script or captions):
        raise ValueError(f"an axis run (EX3 F-L1) stops by {registry.AXIS_STOP!r} and takes no script or captions, "
                         f"not stop {stop!r}")
    if axis:
        fps, step_of = 1.0, None
    elif "fps" in clock:
        fps = float(clock["fps"])
        step_of = None  # the runner's speed decides
    else:
        fps = 1.0 / float(clock["frame_dt"])
        dt = float(clock["frame_dt"])
        step_of = dt
    t0 = time.process_time()
    try:
        sim = viz["simulation"](params, seed, keep)
    except Refusal as e:
        raise PointRefused(e.text, e.hint) from None
    runner = Runner(sim, keep, queue.Queue(), fps=fps, make_world=make_world,
                    world_info={"preset": base, "backend_notes": notes})

    def fail(why, checks=None):
        raise RunFailed(f"{label}: {why}", checks)

    try:  # Runner.start, with the world's refusal while it shows itself told apart from a failure (D14)
        runner._start_world()
    except Refusal as e:
        raise PointRefused(e.text, e.hint) from None
    except Exception as e:  # noqa: BLE001 - the world was not built: nothing is shipped
        fail(f"the world was not built: {type(e).__name__}: {e}")
    if out.errors:
        fail(f"the world was not built: {[render_in(e) for e in out.errors]}")
    runner._state("start")
    if axis:  # EX3 F-L1: the frames at the positions the world gives, none dropped, nothing played
        _run_axis(runner, keep, out, fail, label, log)
        keep({"type": "end", "t": runner.sim.t, "reason": end_reason})
        out.cpu_s = time.process_time() - t0
        out.t_end = runner.sim.t
        if out.failed_at:  # every position is a place of its own (EX3 F-L1): a check ✗ at any of them fails the point
            keys = list(dict.fromkeys((w, cid) for w, cid, _z in out.failed_at))
            fail(f"a check ends ✗ at a position: {[f'{cid} (world {w}) at z = {z:g}' for w, cid, z in out.failed_at]}",
                 [out.labels.get(k, k[1]) for k in keys])
        _fail_checks(out, fail, log, label)
        return out
    if clock.get("speed") is not None:
        runner.handle({"cmd": "speed", "args": {"value": float(clock["speed"])}})
    runner.handle({"cmd": "play"})

    def frame_of(at):
        return int(round(float(at) * fps)) if step_of is None else int(round(float(at) / step_of))

    if "seconds" in stop:
        n = int(round(float(stop["seconds"]) * fps))
    else:
        n = None
    at_frame: dict = {}
    for c in script or []:
        k = frame_of(c["at"])
        at_frame.setdefault(min(n - 1, k) if n else k, []).append(("cmd", c))
    for i, c in enumerate(captions or []):
        k = frame_of(c["at"])
        at_frame.setdefault(min(n - 1, k) if n else k, []).append(("caption", i, c))
    last = time.monotonic()
    k = 0
    t_stop = float(stop["world_s"]) if "world_s" in stop else None
    max_t = float(stop["max_world_s"]) if "max_world_s" in stop else None
    ev_frame = None  # the frame number after the stop event's own frame (the stop event's frame is ev_frame − 1)
    one_more = False  # the stop moment fell within the stop event's own frame: one more full frame step (R2-F F3)
    while True:
        try:
            if k:
                if step_of is None:
                    target = runner.sim.t + runner.speed / fps
                    if one_more:  # a full frame step after the stop event's frame
                        pass
                    elif t_stop is not None:  # an atlas on the played clock (EX2 §5 F1): its last frame at the stop
                        target = min(target, t_stop)
                    elif max_t is not None:
                        target = min(target, max_t)
                    runner._advance(target)
                else:
                    target = k * step_of
                    if one_more:
                        pass
                    elif t_stop is not None:
                        target = min(target, t_stop)
                    elif max_t is not None:
                        target = min(target, max_t)
                    runner._advance(target)
            for item in at_frame.get(k, []):
                if item[0] == "cmd":
                    runner.handle({"cmd": item[1]["cmd"], "args": dict(item[1].get("args") or {})})
                else:
                    _i, c = item[1], item[2]
                    cap = {"type": "caption", "t": runner.sim.t, "text": c["text"], "n": _i, "at": c["at"]}
                    if c.get("hold") is not None:
                        cap["hold"] = c["hold"]
                    keep(cap)
            runner._frame(0.0)  # keep() drops the runner's timing fields
        except Exception as e:  # noqa: BLE001 - the physics failed: nothing is shipped
            fail(f"frame {k}" + (f" of {n}" if n else "") + f": {type(e).__name__}: {e}")
        if out.errors:
            fail(f"the world reported an error at frame {k}: {render_in(out.errors[0])}")
        if log is not None and time.monotonic() - last > 60:
            last = time.monotonic()
            log(f"  {label}: frame {k + 1}" + (f" of {n}" if n else "") + f", t = {runner.sim.t:.6g}")
        k += 1
        if n is not None:
            if k >= n:
                break
            continue
        if one_more:
            break
        if stop_event is not None and out.stop_event_t is not None and t_stop is None:
            t_stop = out.stop_event_t + float(stop.get("after_s", 0.0))
            ev_frame = k
        if t_stop is not None and runner.sim.t >= t_stop * (1 - 1e-12) - 1e-12:
            if ev_frame == k:  # the stop event's frame would be the last: one more frame step (review R2-F F3)
                one_more = True
                continue
            break
        if t_stop is None and max_t is not None and runner.sim.t >= max_t * (1 - 1e-12):
            got = ", ".join(f"{k} {out.counts.get(k, 0)} of {n}" for k, n in want.items())
            fail(f"the stop events {sorted(want)!r} did not reach their counts by the world time {max_t:g} s "
                 f"(max_world_s; counted: {got})")
    keep({"type": "end", "t": runner.sim.t, "reason": end_reason})
    if n is not None and out.frames != n:
        fail(f"{out.frames} frames instead of {n}")
    out.cpu_s = time.process_time() - t0
    out.t_end = runner.sim.t
    _fail_checks(out, fail, log, label)
    return out


def _fail_checks(out: Outcome, fail, log, label: str):
    """A run fails when a check's last state is ✗; a check that was ✗ before its last state is logged."""
    bad = sorted(f"{cid} (world {w})" for (w, cid), st in out.checks.items() if st == "failed")
    if bad:
        fail(f"{len(bad)} check(s) end failed: {', '.join(bad)}",
             [out.labels.get(k, k[1]) for k in sorted(out.checks) if out.checks[k] == "failed"])
    if out.flips and log is not None:
        log(f"  note: {label}: a check was ✗ before its last state: "
            f"{sorted({f'{cid} (world {w})' for w, cid, _t in out.flips})}")


def axis_values(sim) -> list[float]:
    """The positions of an axis point (EX3 F-L1): the world's ``axis_values()``, checked: a non-empty, strictly
    increasing list of finite numbers (ValueError naming what is wrong)."""
    get = getattr(sim, "axis_values", None)
    if not callable(get):
        raise ValueError("the world gives no positions: an axis screen's world defines axis_values() (EX3 F-L1)")
    vals = get()
    try:
        zs = [float(z) for z in vals]
    except (TypeError, ValueError):
        raise ValueError(f"axis_values() gave {vals!r}: a list of numbers") from None
    if not zs:
        raise ValueError("axis_values() gave no position")
    if not all(np.isfinite(zs)):
        raise ValueError(f"axis_values() gave a position that is not finite: {zs}")
    if any(b <= a for a, b in zip(zs, zs[1:])):
        raise ValueError(f"axis_values() must increase strictly (one frame per position): {zs}")
    return zs


def _run_axis(runner, keep, out: Outcome, fail, label: str, log):
    """The frames of an axis point (EX3 F-L1): one at each of the world's positions, after ``advance(z)``, which sets the
    world's ``t`` to z."""
    try:
        zs = axis_values(runner.sim)
    except Exception as e:  # noqa: BLE001 - nothing to ship without the positions
        fail(f"{type(e).__name__}: {e}")
    last = time.monotonic()
    for k, z in enumerate(zs):
        try:
            runner.sim.advance(z)
            if runner.sim.t != z:
                raise ValueError(f"advance({z!r}) left the world at t = {runner.sim.t!r}: an axis world's advance(z) "
                                 f"moves its screen to z and sets its t to z")
            runner._frame(0.0)  # keep() drops the runner's timing fields
        except Exception as e:  # noqa: BLE001 - the physics failed: nothing is shipped
            fail(f"position {k} of {len(zs)} (z = {z:g}): {type(e).__name__}: {e}")
        if out.errors:
            fail(f"the world reported an error at position {k} (z = {z:g}): {render_in(out.errors[0])}")
        if log is not None and time.monotonic() - last > 60:
            last = time.monotonic()
            log(f"  {label}: position {k + 1} of {len(zs)}, z = {z:.6g}")


# --- an image's quantisation (EX3 F-L3) ----------------------------------------------------------------------------------
#: an image's codes: 6 significant bits, 0 … IMAGE_TOP, one per byte (one code per byte compresses better under gzip
#: than four codes packed into three bytes: measured for the strip's images at 64²–128², 15–56 % smaller)
IMAGE_TOP = 63
_U1 = 255


def quantize_image(img, enc: str = "rgb6") -> protocol.Quantized:
    """An image (EX3 F-L3): a float array (H, W, 3), its values in their physical unit (an irradiance per colour
    channel), quantised to 6 bits per value with one range for the whole image (its colours keep their ratios): codes v =
    0 … 63, one per byte, ``rgb6`` linear from the image's least value L to its greatest H (x = L + v/63·(H − L)),
    ``rgb6sqrt`` on a square-root scale from 0 (x = H·(v/63)²; negative values clipped to 0). Stored as an ordinary
    quantised ``u1`` blob whose ``q`` the decoders already read (``protocol.dequantize``, ``api.js dequantize``: x = L +
    v/255·(H′ − L), or H′·(v/255)²): its range is written as H′ = L + (H − L)·255/63 (sqrt: H′ = H·(255/63)²), so that
    the code v decodes to the 6-bit level v/63; ``q`` also says ``bits: 6`` (read by no decoder). The range is widened
    to a short decimal form as ``protocol.quantize`` does (≤ 2·10⁻³ of it). ValueError for another shape, a value
    that is not finite, or an encoding that is not an image's."""
    if enc not in registry.IMAGE_ENCODINGS:
        raise ValueError(f"{enc!r} is not an image's quantisation ({list(registry.IMAGE_ENCODINGS)})")
    x = np.asarray(img)
    if x.ndim != 3 or x.shape[2] != 3 or x.shape[0] < 1 or x.shape[1] < 1 or x.dtype.kind not in "fiu":
        raise ValueError(f"an image is a numeric array (H, W, 3), not {x.dtype} {tuple(x.shape)}")
    x = x.astype(np.float64)
    if not np.isfinite(x).all():
        raise ValueError(f"an image's values are finite ({int((~np.isfinite(x)).sum())} of {x.size} are not)")
    sqrt = enc == "rgb6sqrt"
    if sqrt:
        x = np.clip(x, 0.0, None)
    lo, hi = (0.0 if sqrt else float(x.min())), float(x.max())
    lo, hi = (float(v) for v in protocol._short_range(np.float64(lo), np.float64(hi)))
    if sqrt:
        lo = 0.0
        v = np.rint(np.sqrt(x / hi) * IMAGE_TOP) if hi > 0 else np.zeros_like(x)
        hq = hi * (_U1 / IMAGE_TOP) ** 2
    else:
        v = np.rint((x - lo) / (hi - lo) * IMAGE_TOP) if hi > lo else np.zeros_like(x)
        hq = lo + (hi - lo) * (_U1 / IMAGE_TOP)
    codes = np.clip(v, 0, IMAGE_TOP).astype(np.uint8)
    q = {"enc": "sqrt" if sqrt else "lin", "lo": lo, "hi": hq, "bits": 6}
    dec = protocol.dequantize(codes, "u1", q).astype(np.float64)
    return protocol.Quantized(codes, q, float(np.abs(dec - x).max()), hi - lo)


# --- packing (design §1.3) ------------------------------------------------------------------------------------------
def _jsonable(x):
    return json.dumps(protocol.clean(x), sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _blob_sig(b) -> tuple:
    """What decides a stored blob's bytes: its codes (or array) and ``q``."""
    if isinstance(b, protocol.Quantized):
        return (b.codes.dtype.str, b.codes.shape, b.codes.tobytes(), _jsonable(b.q))
    a = np.ascontiguousarray(np.asarray(b))
    return (a.dtype.str, a.shape, a.tobytes(), None)


class Packer:
    """Packs a run's messages for a point file or a quantised recording (the module's docstring). ``quantize``: a
    screen's map ``{"<type>.<blob>[|<blob>…]": encoding}``; ``drop``: ``{"types": [...], "frame_blobs": [...],
    "blobs": ["<type>.<blob>[*]", …]}``;
    ``base``: the screen's base header ``(meta, blobs)`` as packed (``pack_base``), or None (a full header);
    ``base_sha``: the hex sha256 of the base header's file, written into a delta as ``$base``. ``quant`` collects, per
    ``<type>.<blob>``, the encoding and the largest error and relative error (to the range) seen."""

    def __init__(self, quantize: dict | None = None, drop: dict | None = None, base: tuple | None = None,
                 base_sha: str | None = None):
        self.qmap: dict = {}
        for typ, blob, enc in registry.quantize_items(quantize or {}):
            self.qmap[(typ, blob)] = enc
        drop = drop or {}
        self.drop_types = set(drop.get("types") or [])
        self.drop_frame_blobs = set(drop.get("frame_blobs") or [])
        self.drop_blobs = registry.drop_blob_rules(drop)  # (type, name, prefix): frame_blobs and blobs (EX2 §5 F8)
        self.base = base
        self.base_sha = base_sha
        self.quant: dict = {}

    def _note(self, key: str, enc: str, qb):
        if not isinstance(qb, protocol.Quantized):
            return
        e = self.quant.setdefault(key, {"enc": enc, "max_err": None, "max_rel": None})
        err = qb.max_err
        span = qb.span
        rel = ([a / s if s > 0 else 0.0 for a, s in zip(err, span)] if isinstance(err, list)
               else (err / span if span > 0 else 0.0))
        for k, v in (("max_err", err), ("max_rel", rel)):
            old = e[k]
            if old is None:
                e[k] = v
            elif isinstance(v, list) and isinstance(old, list) and len(v) == len(old):
                e[k] = [max(a, b) for a, b in zip(old, v)]
            else:  # the columns changed between messages: one number
                e[k] = max(max(old) if isinstance(old, list) else old, max(v) if isinstance(v, list) else v)

    def dropped(self, typ: str, name: str) -> bool:
        """Whether a blob of a message type is dropped (``frame_blobs``; ``blobs``, a name ending with ``*`` a
        prefix)."""
        return any(t == typ and (name.startswith(b) if prefix else name == b) for t, b, prefix in self.drop_blobs)

    def blobs(self, typ: str, blobs: dict | None) -> dict:
        """A message's blobs with the dropped blobs left out (``frame_blobs``, ``blobs``) and the map's blobs
        quantised."""
        out = {}
        for name, arr in (blobs or {}).items():
            if self.dropped(typ, name):
                continue
            enc = self.qmap.get((typ, name))
            if enc is not None and not isinstance(arr, protocol.Quantized):
                a = np.asarray(arr)
                if enc in registry.IMAGE_ENCODINGS:  # an image (EX3 F-L3): 6 bits, one range
                    arr = quantize_image(a, enc)
                    self._note(f"{typ}.{name}", enc, arr)
                elif a.dtype.kind in "fiu" and a.size:
                    arr = protocol.quantize(a, enc)
                    self._note(f"{typ}.{name}", enc, arr)
            out[name] = arr
        return out

    def pack_base(self, meta: dict, blobs: dict | None) -> tuple:
        """The base header as stored (its blobs quantised): what ``base`` takes and the base file holds."""
        return dict(meta), self.blobs("header", blobs)

    def packed(self, meta: dict, blobs: dict | None = None) -> tuple[dict, dict] | None:
        """One message as packed, ``(meta, blobs)`` before encoding (its blobs dropped and quantised, a header as a
        delta), or None when its type is dropped."""
        typ = meta.get("type")
        if typ in self.drop_types:
            return None
        b = self.blobs(typ, blobs)
        if typ == "header" and self.base is not None:
            meta, b = self.delta(meta, b)
        return meta, b

    def message(self, meta: dict, blobs: dict | None = None) -> bytes | None:
        """One message encoded as packed, or None when its type is dropped."""
        pk = self.packed(meta, blobs)
        return None if pk is None else protocol.encode(*pk)

    def delta(self, meta: dict, blobs: dict) -> tuple[dict, dict]:
        bmeta, bblobs = self.base
        out = {"type": "header", "t": meta.get("t"), "$delta": True}
        if self.base_sha:
            out["$base"] = self.base_sha
        for k, v in meta.items():
            if k in ("type", "t", "blobs"):
                continue
            if k not in bmeta or _jsonable(v) != _jsonable(bmeta[k]):
                out[k] = v
        gone = sorted(k for k in bmeta if k not in meta and k not in ("type", "t", "blobs"))
        if gone:
            out["$drop"] = gone
        ob = {n: a for n, a in blobs.items() if n not in bblobs or _blob_sig(a) != _blob_sig(bblobs[n])}
        gone_b = sorted(n for n in bblobs if n not in blobs)
        if gone_b:
            out["$drop_blobs"] = gone_b
        return out, ob


def merge_header(base: tuple, delta: tuple) -> tuple[dict, dict]:
    """A point's full header from the base header and its delta, both decoded ``(meta, blobs)`` (what the player does):
    ``{...base, ...delta}`` without the ``$``-keys and the dropped keys; blobs: the base's overridden by the delta's."""
    bmeta, bblobs = base
    dmeta, dblobs = delta
    if not dmeta.get("$delta"):
        return dmeta, dblobs
    meta = {k: v for k, v in bmeta.items() if k != "blobs"}
    meta.update({k: v for k, v in dmeta.items() if k != "blobs"})
    for k in list(dmeta.get("$drop") or []) + ["$delta", "$base", "$drop", "$drop_blobs"]:
        meta.pop(k, None)
    blobs = {n: a for n, a in bblobs.items() if n not in (dmeta.get("$drop_blobs") or [])}
    blobs.update(dblobs)
    return meta, blobs


def stream(messages: list[bytes]) -> bytes:
    """An ``LFVREC1`` stream of encoded messages."""
    return protocol.MAGIC + b"".join(protocol.frame_stream_item(m) for m in messages)


def gz(data: bytes) -> bytes:
    """gzip -9 with mtime 0: the same bytes for the same data."""
    return gzip.compress(data, compresslevel=9, mtime=0)


def read_stream(data: bytes, raw: bool = False, pool: dict | None = None) -> list[tuple[dict, dict]]:
    """The decoded messages of an ``LFVREC1`` stream (gzip or not); ``pool``: the atlas's pool (``read_pool_file``)
    for a point with pooled blobs (EX2 §5 F10)."""
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    if not data.startswith(protocol.MAGIC):
        raise ValueError("not an LFVREC1 stream")
    return [protocol.decode(m, raw=raw, pool=pool) for _o, m in protocol.iter_stream(data, len(protocol.MAGIC))]


# --- an atlas's pool of shared blobs (EX2 §5 F10) -----------------------------------------------------------------------
#: a blob is pooled only when its stored bytes are at least this many (smaller ones cost less than their reference)
POOL_MIN_BYTES = 256


def pool_ids(items: list[tuple[dict, dict]]) -> set:
    """The pool ids of a packed point's blobs large enough to be pooled (``POOL_MIN_BYTES``)."""
    out = set()
    for _meta, blobs in items:
        for arr in (blobs or {}).values():
            if isinstance(arr, protocol.PoolRef):
                continue
            _d, raw = protocol.stored(arr)
            if len(raw) >= POOL_MIN_BYTES:
                out.add(protocol.pool_id(arr))
    return out


def pool_points(points: list[list[tuple[dict, dict]] | None]) -> tuple[list, dict]:
    """The pool of an atlas's packed points (each a list of packed ``(meta, blobs)``, or None): every blob of at least
    ``POOL_MIN_BYTES`` whose bytes occur in two or more points is kept once. Returns (the points with those blobs
    replaced by ``protocol.PoolRef``, the pool ``{id: blob}`` in the order of first use)."""
    count: dict = {}
    for items in points:
        for i in pool_ids(items or []):
            count[i] = count.get(i, 0) + 1
    shared = {i for i, n in count.items() if n >= 2}
    pool: dict = {}
    out = []
    for items in points:
        if items is None:
            out.append(None)
            continue
        new = []
        for meta, blobs in items:
            nb = {}
            for name, arr in (blobs or {}).items():
                pid = None if isinstance(arr, protocol.PoolRef) else protocol.pool_id(arr)
                if pid in shared and len(protocol.stored(arr)[1]) >= POOL_MIN_BYTES:
                    pool.setdefault(pid, arr)
                    nb[name] = protocol.PoolRef(pid)
                else:
                    nb[name] = arr
            new.append((meta, nb))
        out.append(new)
    return out, pool


def pool_file(pool: dict) -> bytes:
    """An atlas's pool file: gzip of an ``LFVREC1`` stream of one message ``{"type": "pool"}`` with the pooled blobs."""
    return gz(stream([protocol.encode({"type": "pool"}, pool)]))


def read_pool_file(data: bytes) -> dict:
    """``protocol.read_pool`` of a pool file."""
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    if not data.startswith(protocol.MAGIC):
        raise ValueError("not an LFVREC1 stream")
    return protocol.read_pool(next(m for _o, m in protocol.iter_stream(data, len(protocol.MAGIC))))


def unpool(data: bytes, pool_data: bytes | None) -> bytes:
    """A point's file with its pooled blobs put back (the bytes the point would have without a pool): a live point is
    never pooled (EX2 §5 F10). A point without pooled blobs is returned as it is."""
    raw = gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
    items = [m for _o, m in protocol.iter_stream(raw, len(protocol.MAGIC))]
    if not any("pool" in d for m in items for d in protocol.peek_meta(m).get("blobs", [])):
        return data
    pool = read_pool_file(pool_data)
    out = []
    for m in items:
        if not any("pool" in d for d in protocol.peek_meta(m).get("blobs", [])):
            out.append(m)
            continue
        meta, blobs = protocol.decode(m, raw=True, pool=pool)
        q = {d["name"]: d.get("q") for d in meta.get("blobs", [])}
        blobs = {k: (protocol.Quantized(v, q[k]) if q.get(k) else v) for k, v in blobs.items()}
        out.append(protocol.encode({k: v for k, v in meta.items() if k != "blobs"}, blobs))
    return gz(stream(out))
