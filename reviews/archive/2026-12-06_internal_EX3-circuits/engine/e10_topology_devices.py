"""E10: the topology refusals with devices. DeviceElement inherits Element.links(), which declares a DC path from the
first terminal to every other one, so a transformer's isolated secondary and a MOSFET's gate count as DC-connected.
(a) a transformer device whose secondary floats (a resistor across it, no ground): what dc() and transient() do;
(b) the same with Coupled windings (the solver's own element), which declares per-winding links;
(c) a MOSFET whose gate is driven by nothing.
Run: drun.sh e10 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e10_topology_devices.py
"""
import numpy as np

from lfphys.codes import code_of
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD


def attempt(label, c, what):
    try:
        if what == "dc":
            r = c.dc()
            v = {k: float(np.asarray(x)) for k, x in r["v"].items()}
            print(f"{label}: dc() returned method {r['method']}, node voltages {v}")
        else:
            tr = c.transient(1e-3, t_points=np.array([1e-3]))
            out = tr.run()
            print(f"{label}: transient ran, v at 1 ms {{{', '.join(f'{k}: {float(x[-1]):.4g}' for k, x in out['v'].items())}}}")
    except Exception as exc:  # noqa: BLE001
        print(f"{label}: {type(exc).__name__} code={code_of(exc)}: {exc}")


for what in ("dc", "transient"):
    c = K.Circuit()
    c.add(K.VSource("V1", "p", "0", K.Sine(1e3, peak=1.0)),
          CD.as_element(CD.Transformer((10.0, 1.0), (0.1, 0.01), (1e-6, 0.0), L_m=1e-3), "T1", "p", "0", "s1", "s2"),
          K.Resistor("RL", "s1", "s2", 10.0))
    attempt(f"(a) device transformer, floating secondary, {what}", c, what)
    c = K.Circuit()
    c.add(K.VSource("V1", "p", "0", K.Sine(1e3, peak=1.0)),
          K.Coupled("T1", [("p", "0"), ("s1", "s2")], [1e-3, 1e-5], 0.999, dcr=[0.1, 0.01]),
          K.Resistor("RL", "s1", "s2", 10.0))
    attempt(f"(b) Coupled windings, floating secondary, {what}", c, what)
c = K.Circuit()
c.add(K.VSource("V1", "d", "0", K.DC(10.0)), K.Resistor("R1", "d", "dd", 10.0),
      CD.as_element(CD.Mosfet(CD.MOSFETS["ipa60r280cfd7"]), "Q1", "dd", "g", "0"))
attempt("(c) MOSFET with its gate connected to nothing, dc", c, "dc")
