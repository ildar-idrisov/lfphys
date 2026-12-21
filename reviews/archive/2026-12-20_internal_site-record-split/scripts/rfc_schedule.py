# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review RFC (CI record split): the record phase's wall time by list scheduling.

    python3 scripts/rfc_schedule.py --matrix out/plan_matrix.json --jobs out/ci_run_49668654829_record_jobs.json

Every matrix entry gets a duration: a whole world its job's minutes in push run 49668654829 (the run that recorded
every world); a part ``MINUTES[<world>.<part>]`` (site/plan.py) plus the median set-up of that run's jobs (job minus
its record step); a part not in ``MINUTES`` the rest of its world's record step in that run (the world's step minus
its listed parts, at least 0) plus the set-up. The jobs are then started in an order, each on the first slot of
``max-parallel`` that frees (GitHub's start order is not documented: the run above started them in the matrix's
order), and the record phase ends with the last job. Printed: the matrix's order (longest first, ``MINUTES``), the
registry's order, 20 slots, the same with some durations scaled (a slow runner, r03's estimates off), and the spread
over random orders (if GitHub took the entries in any order).
"""

from __future__ import annotations

import argparse
import datetime as dt
import heapq
import json
import random
import statistics
import sys
from pathlib import Path


def _t(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def ci_minutes(path: Path) -> tuple[dict, dict, float]:
    """{world: job minutes}, {world: record step minutes}, the median set-up (job minus record step) of the run."""
    rows = json.loads(Path(path).read_text(encoding="utf-8"))["record_jobs"]
    job, step, setup = {}, {}, []
    for r in rows:
        world = r["name"].split("(", 1)[1].split(",", 1)[0].strip()
        job[world] = (_t(r["completed_at"]) - _t(r["started_at"])).total_seconds() / 60
        step[world] = (_t(r["record_step_completed_at"]) - _t(r["record_step_started_at"])).total_seconds() / 60
        setup.append(job[world] - step[world])
    return job, step, statistics.median(setup)


def durations(entries: list[dict], minutes: dict, job: dict, step: dict, setup: float) -> list[float]:
    out = []
    for e in entries:
        w, p = e["world"], e.get("part")
        if not p:
            out.append(job[w] if w in job else minutes.get(w, 0) + setup)
            continue
        stem = f"{w}.{p}"
        if stem in minutes:
            out.append(minutes[stem] + setup)
        else:
            listed = sum(v for k, v in minutes.items() if k.startswith(w + "."))
            out.append(max(0.0, step.get(w, 0.0) - listed) + setup)
    return out


def makespan(durs: list[float], slots: int) -> tuple[float, list[float]]:
    """List scheduling in the given order on ``slots`` slots: (the end of the last job, each job's start)."""
    free = [0.0] * slots
    heapq.heapify(free)
    starts, end = [], 0.0
    for d in durs:
        s = heapq.heappop(free)
        starts.append(s)
        end = max(end, s + d)
        heapq.heappush(free, s + d)
    return end, starts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The record phase's wall time of the split matrix by list scheduling "
                                             "(review RFC).")
    ap.add_argument("--matrix", required=True, help="site/plan.py --matrix's JSON")
    ap.add_argument("--jobs", required=True, help="the trimmed job table of push run 49668654829 (out/)")
    ap.add_argument("--viz", default="/lf/visualizations", help="the visualizations folder (site/plan.py's MINUTES)")
    ap.add_argument("--slots", type=int, default=8, help="max-parallel")
    ap.add_argument("--random", type=int, default=2000, help="random orders to try")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(Path(a.viz) / "site"))
    sys.path.insert(0, str(Path(a.viz) / "server"))
    import plan as P  # noqa: PLC0415

    entries = json.loads(Path(a.matrix).read_text(encoding="utf-8"))["include"]
    job, step, setup = ci_minutes(Path(a.jobs))
    durs = durations(entries, P.MINUTES, job, step, setup)
    print(f"entries {len(entries)}; set-up per job (median of the run) {setup:.2f} min; total work {sum(durs):.0f} "
          f"min; total / {a.slots} = {sum(durs) / a.slots:.1f} min; longest job {max(durs):.1f} min")
    print("the run itself: whole worlds, registry order, 8 slots:",
          f"{makespan([job[w] for w in sorted(job)], 8)[0]:.1f} min (observed 181.8)")
    unlisted = [f"{e['world']}.{e['part']}" for e in entries if e.get("part") and f"{e['world']}.{e['part']}"
                not in P.MINUTES]
    print(f"parts not in MINUTES (counted 0, after the rest): {unlisted}")
    print()
    end, starts = makespan(durs, a.slots)
    print(f"matrix order (MINUTES, longest first), {a.slots} slots: record phase {end:.1f} min")
    for e, d, s in zip(entries, durs, starts):
        stem = f"{e['world']}.{e['part']}" if e.get("part") else e["world"]
        print(f"  start {s:6.1f}  end {s + d:6.1f}  {d:6.1f} min  {stem}")
    # the registry's order: the same matrix without the sort (every entry 0 minutes: the stable sort keeps it)
    reg_entries = P.matrix(P.plan(None), "stale", False, minutes={})["include"]
    by_stem = {P.stem(e): d for e, d in zip(entries, durs)}
    assert sorted(by_stem) == sorted(P.stem(e) for e in reg_entries), "the matrix file is not this code's"
    reg_durs = [by_stem[P.stem(e)] for e in reg_entries]
    print(f"registry order, {a.slots} slots: {makespan(reg_durs, a.slots)[0]:.1f} min")
    print(f"matrix order, 20 slots: {makespan(durs, 20)[0]:.1f} min")
    print()
    print("sensitivity (matrix order, re-sorted by the scaled durations is NOT done: the order is MINUTES'):")
    for label, f in [("every job x1.5 (a slow runner everywhere)", lambda e: 1.5),
                     ("every job x2 (STATUS V55's slowest runner)", lambda e: 2.0),
                     ("r03's parts x1.5 (its CI minutes are estimates)", lambda e: 1.5 if e["world"].startswith("r03")
                      else 1.0),
                     ("u45 soft alone x2 (one slow runner)", lambda e: 2.0 if e.get("part") == "soft" else 1.0)]:
        sd = [d * f(e) for e, d in zip(entries, durs)]
        print(f"  {label}: {makespan(sd, a.slots)[0]:.1f} min; longest job {max(sd):.1f}")
    print()
    rnd = random.Random(20261220)
    spans = []
    for _ in range(a.random):
        perm = list(range(len(durs)))
        rnd.shuffle(perm)
        spans.append(makespan([durs[i] for i in perm], a.slots)[0])
    spans.sort()
    q = lambda p: spans[min(len(spans) - 1, int(p * len(spans)))]  # noqa: E731
    print(f"random orders ({a.random}), {a.slots} slots: min {spans[0]:.1f}, median {q(0.5):.1f}, 90 % {q(0.9):.1f}, "
          f"max {spans[-1]:.1f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
