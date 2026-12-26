# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design: the Westminster model motor (armature 44 x 30 x 12 mm with winding grooves, 10 turns ASSUMED, between one pair of
Magnadurs in the yoke): the linkage Psi(theta) of the coil, its torque by I dPsi/dtheta and by the path integral of r x (I dl x
B), the split-tube commutator (dead arc, brushes set wrong), the start, the dead position, the stalled winding's heating; all for
two places of the turns: "grooves" (27 x 41 mm, spread over +-5 mm of the block's thickness) and "outside" (31 x 45 mm, all in
one plane: the widest turn, this section's first version)."""
from __future__ import annotations

import argparse
import math

import numpy as np
from scipy.integrate import solve_ivp

from s30_common import Yoke
from lfphys.core.data import COPPER_IACS as CU

RHO, C_CU, D_CU, ALPHA = CU["rho20"], 385.0, CU["density"], CU["alpha20"]
#: half the turn's width (m), its length along the shaft (m), the layers' offsets along the coil's normal (m)
CASES = {"grooves": (0.0135, 0.041, np.linspace(-.005, .005, 5)), "outside": (0.0155, 0.045, np.zeros(1))}


def e_n(th):
    """The coil's in-plane direction across the shaft and its normal; theta = the angle from B (x) to the normal, the
    shaft along y."""
    return np.array([-math.sin(th), 0, math.cos(th)]), np.array([math.cos(th), 0, math.sin(th)])


def linkage(y, th, a, l, off, N, n=24):
    x, w = np.polynomial.legendre.leggauss(n)
    e, nn = e_n(th)
    U, V = np.meshgrid(a * x, l / 2 * x, indexing="ij")
    W = np.outer(w, w) * a * l / 2
    P = U[..., None] * e + V[..., None] * np.array([0, 1.0, 0])
    return N * np.mean([np.sum(W * (y.B(P + o * nn) @ nn)) for o in off])


def torque_path(y, th, a, l, off, N, I, n=48):
    """The torque about y on N turns with I by r x (I dl x B) over the rectangles; the sense of I gives the normal n."""
    e, nn = e_n(th)
    yy = np.array([0, 1.0, 0])
    c = [(-a, -l / 2), (a, -l / 2), (a, l / 2), (-a, l / 2)]
    if np.dot(np.cross(e, yy), nn) < 0:
        c = c[::-1]
    x, w = np.polynomial.legendre.leggauss(n)
    T = 0.0
    for o in off:
        for p, q in zip(c, c[1:] + c[:1]):
            A = p[0] * e + p[1] * yy; Q = q[0] * e + q[1] * yy
            P = 0.5 * (A + Q) + 0.5 * x[:, None] * (Q - A) + o * nn
            F = np.cross(0.5 * w[:, None] * (Q - A), y.B(P))
            T += np.sum(np.cross(P, F)[:, 1]) / len(off)
    return N * I * T


DEAD = math.radians(15)


def sgn(t, beta=0.0):
    """Current's sign as the brushes give it: + while the commutator's own angle is inside the first half."""
    p = (t - beta) % (2 * math.pi)
    if DEAD < p < math.pi - DEAD:
        return -1.0
    return 1.0 if math.pi + DEAD < p < 2 * math.pi - DEAD else 0.0


def case(lab, y, turns, N, I, full=False):
    ha, l, off = turns
    B0 = y.B(np.zeros((1, 3)))[0, 0]
    print("== %s: gap %.0f mm, B0 %.1f mT; turns %g x %g mm, layers within %+.0f mm, N %d, %.1f A" % (lab, y.gap * 1e3, B0 * 1e3, 2e3 * ha, l * 1e3, 1e3 * off.max(), N, I))
    th = np.radians(np.arange(0, 360.1, 2.0))
    Psi = np.array([linkage(y, t, ha, l, off, N) for t in th])
    c = np.fft.rfft(Psi[:-1]) / (len(th) - 1) * 2
    dP = lambda t: sum(-k * c[k].real * math.sin(k * t) for k in range(1, 22, 2))
    d0 = (0, 15, 30, 45, 60, 75, 90)
    A, P = [-1e3 * I * dP(math.radians(d)) for d in d0], [1e3 * torque_path(y, math.radians(d), ha, l, off, N, I) for d in d0]
    Tm = max(A)
    print("  torque towards the flat position, mN m, at", d0, "deg: I dPsi/dtheta", np.round(A, 3), "| path integral", np.round(P, 3), "(largest difference %.2f %% of the peak)" % (100 * max(abs(a - p) for a, p in zip(A, P)) / Tm),
          "| N I A B0 sin", np.round([1e3 * N * I * 2 * ha * l * B0 * math.sin(math.radians(d)) for d in d0], 3))
    fine = np.arange(0, 90.01, .5); Tf = np.array([-1e3 * I * dP(math.radians(d)) for d in fine]); z = fine[1:][(Tf[1:] * Tf[:-1] < 0)]
    print("  its zeros between 0 and 90 deg:", [float(v) for v in z if v > 0.5], "; the most negative %.3f mN m; the 50 mm arm reads %.2f g at 90 deg" % (Tf.min(), 1e-3 * Tm / .05 / 9.81 * 1e3))
    tt = np.radians(np.arange(0.25, 360, .5))
    base = np.mean([sgn(t) * dP(t) for t in tt])
    print("  commutated mean %.3f mN m = %.2f of the peak (a uniform field without a gap 2/pi = 0.64); brushes turned:" % (1e3 * I * base, 1e3 * I * base / Tm),
          {b: round(float(np.mean([sgn(t, math.radians(b)) * dP(t) for t in tt]) / base), 2) for b in (45, 90, 180)}, "; without a commutator %.0e" % (I * np.mean([dP(t) for t in tt])))
    d = np.arange(0, 180.1, .5); Td = np.array([-1e3 * I * dP(math.radians(x)) * (DEAD < math.radians(x) < math.pi - DEAD) for x in d])
    st = lambda k, Tf: "%.0f" % d[k * Td > Tf][0] if np.any(k * Td > Tf) else "never"
    print("  starts by itself from (deg) against 0.1 / 0.2 / 0.4 mN m:", [st(1, f) for f in (.1, .2, .4)], "; with Br 0.38 T (x 1.9):", [st(1.9, f) for f in (.1, .2, .4)], "; in a uniform B0:",
          ["%.0f" % math.degrees(max(DEAD, math.asin(min(1, 1e-3 * f / (N * I * 2 * ha * l * B0))))) for f in (.1, .2, .4)])
    if full:
        r2 = ha ** 2 + np.mean(off ** 2)
        J = .010 * (.030 ** 2 + .012 ** 2) / 12 + 2 * N * l * .164e-6 * D_CU * r2 + 2 * N * 2 * ha * .164e-6 * D_CU * (ha ** 2 / 3 + np.mean(off ** 2))
        for kB in (1.0, 1.9):
            for Tfr in (.1e-3, .2e-3, .4e-3):
                f = lambda t, u: [u[1], (kB * I * sgn(u[0]) * dP(u[0]) - Tfr) / J]      # turning forward: friction against it
                ev = lambda t, u: u[1]
                ev.terminal = True; ev.direction = -1
                s = solve_ivp(f, (0, 1.5), [math.pi / 2, 1e-6], rtol=1e-7, atol=1e-9, max_step=1e-3, events=ev)
                if s.status == 1:
                    print(f"  Br {.2*kB:.2f} T, friction {Tfr*1e3:.1f} mN m, from 90 deg: starts, stops at {math.degrees(s.y[0, -1]):.0f} deg"); continue
                q = np.interp(math.pi / 2 + np.array([math.pi, 2 * math.pi, 4 * math.pi]), s.y[0], s.t)
                # the flick that carries the coil over from the flat position (0 deg): the angular speed whose energy friction and the reversed torque eat
                ang = np.linspace(0, math.pi, 721); W = np.cumsum([(Tfr - kB * I * sgn(a) * dP(a)) * (ang[1] - ang[0]) for a in ang])
                print(f"  Br {.2*kB:.2f} T, friction {Tfr*1e3:.1f} mN m, from 90 deg: J {J*1e7:.1f} g cm^2, half a turn {q[0]*1e3:.0f} ms, one turn {q[1]*1e3:.0f} ms, two {q[2]*1e3:.0f} ms, then {np.interp(q[2], s.t, s.y[1])*30/math.pi:.0f} rpm;"
                      f" from the flat position a flick of {math.sqrt(2*max(W.max(),0)/J)*30/math.pi:.0f} rpm carries it over")
    return Tm


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--turns", type=int, default=10)
    ap.add_argument("--current", type=float, default=3.0)
    ap.add_argument("--Br", type=float, default=0.20)
    a = ap.parse_args()
    N, I = a.turns, a.current
    y = Yoke(n=1, my=.040, mz=.025, h=.0015, Br=a.Br); y2 = Yoke(n=1, my=.025, mz=.040, h=.0015, Br=a.Br)
    print("(1) Br %.2f T, mu_r 1000; clearance of the 30 x 12 mm block to the magnets %.1f mm" % (a.Br, 1e3 * (y.gap / 2 - math.hypot(.015, .006))))
    Tm = case("turns in the grooves, magnets 40 along the shaft, 25 high", y, CASES["grooves"], N, I, True)
    case("turns outside the former, the same magnets", y, CASES["outside"], N, I, True)
    case("turns in the grooves, magnets turned: 25 along the shaft, 40 high", y2, CASES["grooves"], N, I)
    case("turns outside, magnets turned", y2, CASES["outside"], N, I)
    case("grooves 1 mm deep (29 x 43 mm, +-5 mm)", y, (.0145, .043, np.linspace(-.005, .005, 5)), N, I)
    w = 2 * math.pi * 1500 / 60
    print("(2) back EMF at 1500 rpm (grooves): peak %.3f V, of a 2 V supply %.1f %%; with Br 0.38 T %.3f V: the model motor's speed is set by friction and windage, not by its EMF" % (w * Tm * 1e-3 / I, 100 * w * Tm * 1e-3 / I / 2, 1.9 * w * Tm * 1e-3 / I))
    ha, l, _ = CASES["grooves"]
    A = math.pi / 4 * (.4572e-3) ** 2; L = N * 2 * (2 * ha + l) + .3
    R = RHO * L / A; r = I * I * RHO / (A * A * C_CU * D_CU)
    print("(3) winding: 26 swg 0.457 mm, %.2f m, R %.3f ohm; at %.1f A %.2f W; adiabatic rate %.2f K/s; to 70 C from 20 C %.0f s without cooling" % (L, R, I, I * I * R, r, math.log(1 + ALPHA * 50) / ALPHA / r))
    print("    on a 1.5 V cell or 2 V supply with 0.1-0.3 ohm of contacts and leads: I = %.1f-%.1f A without a limit; the bench supply limits it" % (1.5 / (R + .3), 2 / (R + .1)))
