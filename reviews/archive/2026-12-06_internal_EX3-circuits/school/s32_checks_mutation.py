"""S32: can the world's own checks of a rectifier with a capacitor on AC fail when the bench's physics is wrong?
Mutations: (1) the capacitor at half its value (the bench built with C/2 while the header says C); (2) the diode's
saturation current ×100; (3) the load taken as 2 kΩ while it is labelled 1 kΩ. For each: the world's checks (id, ok)
and the shown output statistics. Also: B.Rectifier.charge_balance (defined, never called by the world) on the true bench.
Run: drun.sh a8 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/school/s32_checks_mutation.py"""
import copy
from lfphys.theories.models import circuit_devices as CD
from s32_ac_filter import viz as VZ
from s32_ac_filter.engine import bench as B

P = {"bench": "rectifier", "source": "ac", "filter": "diode_c", "C_uF": 470, "load": "r1k", "meter": "87v",
     "coupling2": "dc"}


def run(tag):
    VZ._RECT_CACHE.clear()
    msgs = []
    s = VZ.Simulation(dict(P), 1, lambda m, b=None: msgs.append(m))
    s.advance(0.0)
    checks = [(m["id"], m.get("ok", None if m.get("rel") is None else abs(m["rel"]) <= m["tol"])) for m in msgs
              if m.get("type") == "check"]
    st = s.b.stats()
    print(f"{tag}: out_mean {st['out_mean']:.4f} V, ripple {st['out_pp']:.4f} V; checks {checks}")
    return s


s = run("true bench")
qi, qo = s.b.charge_balance()
print(f"charge balance over the period (unused by the world): in {qi:.6e} C, out {qo:.6e} C, rel {(qi - qo) / qi:.2e}")

orig_el = CD.electrolytic
CD.electrolytic = lambda part, f=100.0: dict(orig_el(part, f), C=orig_el(part, f)["C"] * 0.5)
run("mutation 1: C/2")
CD.electrolytic = orig_el

orig_make = CD.DEVICES[B.DIODE]["make"]
def make100():
    d = orig_make()
    d.p = copy.copy(d.p) if hasattr(d, "p") else None
    try:
        d.is_ = d.is_ * 100
    except AttributeError:
        pass
    for name in ("Is", "IS", "i_s", "isat"):
        if hasattr(d, name):
            setattr(d, name, getattr(d, name) * 100)
    return d
CD.DEVICES[B.DIODE]["make"] = make100
run("mutation 2: diode IS x100 (attribute names tried: is_, Is, IS, i_s, isat)")
CD.DEVICES[B.DIODE]["make"] = orig_make

B.LOADS["r1k"] = 2000.0
run("mutation 3: load 2 kOhm labelled 1 kOhm")
B.LOADS["r1k"] = 1000.0
