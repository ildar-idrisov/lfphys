# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-E4b, r03: L5 (the bore inferred from 562 15's «9.5 Ω approx.») and L6 (isotropy).

(1) L5: the former's half-side p from R x 0.95, 1, 1.05 (``coil_section``, wound, 7 cm, fill 0.6): the air inductance
    of 562 15 (Richardson from 5 and 3.33 mm) and the leakage of 562 14 -> 562 14 on the closed core (linear µr 2500,
    3.33 mm cells): L_sigma1, L_sigma2, L_sc = L11 - M²/L22 and k.
(2) L6: the leakage of 562 14 -> 562 14 with the whole core isotropic at µr 30 (the stack's permeability normal to its
    sheets everywhere: an extreme lower bound), 100, 270 (the geometric mean of 2500 and 30), 2500 (3.33 mm).
(3) L1: the 1-D magnetising current's dependence on the path length (arithmetic, no solve): for a stiff source the
    flux, hence H(t) and the losses per volume, are fixed; i = H l_e/N and the core's volume scale with l_e.
"""
import argparse

argparse.ArgumentParser(description=__doc__).parse_args()
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import LD_COILS, ld_winding  # noqa: E402

H = (0.005, 0.0033333333)
print("== (1) L5: the bore from 562 15's resistance")
c15 = LD_COILS["562_15"]
for f in (0.95, 1.0, 1.05):
    p_ = ms.coil_section(c15["turns"], c15["wire"], 0.07, 0.6, shape="wound", R=c15["R"] * f)["p"]

    def coil(key, leg):
        cc = LD_COILS[key]
        sec = ms.coil_section(cc["turns"], cc["wire"], 0.07, 0.6, shape="wound", bore=p_)
        return {"leg": leg, "p": p_, "t": sec["t"], "span": (0.045, 0.115), "turns": cc["turns"], "shape": "wound"}
    La = [ms.u_core_problem([coil("562_15", "left")], None, h).solve([1.0]).psi[0] for h in H]
    Lr = La[1] + (La[1] - La[0]) * H[1] ** 2 / (H[0] ** 2 - H[1] ** 2)
    pr = ms.u_core_problem([coil("562_14", "left"), coil("562_14", "right")], ms.Linear(2500.0), H[1])
    L, _ = pr.solve([1.0, 0.0]).inductance()
    lk = ms.leakage(L, (500, 500))
    print("R x %.2f (%.3f ohm): p %.4f cm, clearance %.2f mm; air L(562 15) %.3f mH; Ls1 %.2f Ls2 %.2f mH, "
          "L_sc %.2f mH, k %.4f" % (f, c15["R"] * f, p_ * 100, (p_ - 0.02) * 1e3, Lr * 1e3, lk["Ls1"] * 1e3,
                                    lk["Ls2"] * 1e3, (L[0, 0] - L[0, 1] ** 2 / L[1, 1]) * 1e3, lk["k"]), flush=True)

print("\n== (2) L6: leakage with an isotropic core of low µ")
for mur in (30.0, 100.0, 270.0, 2500.0):
    pr = ms.u_core_problem([ld_winding("562_14"), ld_winding("562_14", leg="right")], ms.Linear(mur), H[1])
    L, _ = pr.solve([1.0, 0.0]).inductance()
    lk = ms.leakage(L, (500, 500))
    print("µr %6.0f: Ls1 %.2f mH  Ls2 %.2f mH  Lm1 %.4f H  k %.4f" % (mur, lk["Ls1"] * 1e3, lk["Ls2"] * 1e3, lk["Lm1"],
                                                                     lk["k"]), flush=True)

print("\n== (3) L1: the magnetising current against the path length (1-D model, stiff source)")
for le in (0.41, 0.48, 0.56):
    print("l_e %.2f m: i_m and the core loss x %.3f, L_m x %.3f of the centre line's" % (le, le / 0.48, 0.48 / le))
