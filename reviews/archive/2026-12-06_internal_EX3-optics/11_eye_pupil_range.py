# SPDX-License-Identifier: CC0-1.0
"""Check 11: the S36 eye's live controls (pupil 1-8 mm, accommodation «auto» or 0/2/4/8, the axis 0 … 10 D) against
the model's own limit (eye._build refuses an iris beyond the lens's anterior surface, whose reach shrinks as the
Arizona lens's K_ant grows with A). check_params builds the eye at A = 0 only."""
from lfphys.theories.models import eye as E
from s36_lenses.engine import eye_bench as EB
from s36_lenses.eye_world import EyeSimulation

for model in ("arizona", "navarro"):
    for pupil in (6.0, 7.0, 7.5, 8.0):
        first_bad = None
        for A10 in range(0, 101):
            A = A10 / 10
            try:
                E.make_eye(model, A, pupil)
            except ValueError:
                first_bad = A
                break
        print(f"  {model:8s} pupil {pupil} mm: first refused accommodation {first_bad} D")

p = {"eye_scene": "direct", "pupil_mm": 8.0, "accommodation": "auto", "eye_model": "arizona"}
try:
    EyeSimulation.check_params(p)
    print("check_params(direct, pupil 8, auto): accepted")
except Exception as e:  # noqa: BLE001
    print("check_params refused:", e)
try:
    r = EB.accommodation(p, EB.scene_of(p), -250.0)
    print("auto accommodation:", r)
except Exception as e:  # noqa: BLE001
    print(f"auto accommodation raises {type(e).__name__}: {str(e)[:120]}")
