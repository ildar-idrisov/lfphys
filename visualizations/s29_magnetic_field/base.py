# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""What S29's benches share: the check's message, the cursor of an axis screen, numbers as they are shown."""

from __future__ import annotations

import math

import numpy as np

from lfviz.sim import Simulation as BaseSimulation


def r_(x, digits: int = 7):
    """A value only drawn or shown, to ``digits`` significant digits; None for no value; the rounding of a zero is 0."""
    if x is None or not math.isfinite(float(x)):
        return None
    if abs(float(x)) < 1e-12:
        return 0.0
    return float(f"{float(x):.{digits}g}")


def fixed(x, decimals: int):
    """A value to a fixed number of decimals (an angle in a frame: the last digits of a motion cost bytes and say
    nothing); −0 is 0."""
    return None if x is None else round(float(x), decimals) + 0.0


class Bench(BaseSimulation):
    """A bench. An axis bench fills ``self.xs`` (its positions, rising) and ``self.rows`` ([(readings, notes)] at them)."""

    default_speed = 1.0
    speed_range = (0.1, 50.0)
    xs: list = ()
    rows: list = ()

    @classmethod
    def check_params(cls, params):
        return None

    @classmethod
    def estimate_bytes(cls, params):
        return None

    def _check(self, cid, label, value, ref, unit, note, tol=None, ok=None, info=False):
        rel = None
        if ref is not None and value is not None and ref != 0 and ok is None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": self.t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit, "rel": rel,
             "tol": tol, "group": "", "note": note}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        self.emit(d)

    def advance(self, t_target):
        self.t = float(t_target)

    def max_step(self):
        return None

    def axis_values(self):
        return list(self.xs)

    def _k(self) -> int:
        k = int(np.searchsorted(np.asarray(self.xs), self.t + 1e-9, side="right")) - 1
        return max(0, min(len(self.xs) - 1, k))

    def frame(self):
        k = self._k()
        meas, notes = self.rows[k]
        out = {"k": k, "meas": meas}
        if notes:
            out["meas_note"] = notes
        return out, {}
