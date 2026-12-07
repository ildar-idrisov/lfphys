"""c06b: from c06's saved history: the thin wires against the line theory after the loop is at rest (the world's
«late» information check), and the far end's agreement."""
import numpy as np
# (root path fixed by the responder when the review was moved to archive/, 2026-12-06)
d = np.load("/lf/reviews/archive/2026-12-06_internal_EX3-lines/out/c06_history_copper.npz")
t, I, It, dc = d["t"], d["I_load"], d["I_tem"], 3.6467682607500214e-06
rest = np.nonzero(np.abs(It / dc - 1) < 1e-5)[0]
j = int(rest[0])
print(f"first time the line theory is within 1e-5 of DC: {t[j]:.6g} s")
late = np.abs(I[j:] / It[j:] - 1)
print(f"largest |thin wires / line theory - 1| from then on: {late.max():.3e} at t = {t[j + int(np.argmax(late))]:.4g} s")
for k in range(j - 3, t.size):
    print(f"   t = {t[k]:10.4g} s  I/I_tem - 1 = {I[k]/It[k]-1:+.3e}  far_tw/far_tem - 1 = {d['I_far_tw'][k]/d['I_far_tem'][k]-1:+.3e}")
