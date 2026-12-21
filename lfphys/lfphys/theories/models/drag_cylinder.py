# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The drag of circular cylinders: a long cylinder in cross-flow (a pendulum's thread or rod) and a thin disc moving
broadside (a damper) (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.1, step E-OSC; the sources and
their quotations: ``lfphys/sources/oscillators_2026-12-19.md``).

**A long circular cylinder in steady cross-flow** (``cd_cross``). The drag per unit length is F' = (1/2) rho C_D d U^2
(d the diameter, U the speed normal to the axis), Re = U d / nu. No closed form covers the school's range: creeping
flow has no Stokes solution for a cylinder (Stokes's paradox, Lamb Art. 343), Oseen's linearisation gives Lamb's
leading term at small Re, and above it the wake and its vortices set the drag. So the drag is a correlation of
measurements and computations, a model outside the core.
The correlation is Sucker & Brauer's (Wärme- und Stoffübertragung 8, 149 (1975); the paper itself not read: paywalled),
as printed by H. Martin, «The generalized Lévêque equation and its use to predict heat or mass transfer from fluid
friction», Proc. 20th National Heat Transfer Conference (UIT, Maratea, 2002), pp. 21-29: the legend of his Fig. 7,
«cD =6.8/Re^0.89 +1.96/Re^0.5 + +(1.18-1/(2500/Re+Re/1100))», labelled «cD-Sucker&Brauer», and his text: «The original
drag coefficient (Sucker and Brauer [19]) is cD=cF (from eqn. (18), with xS=1, xN=1)», where eqn. (18) reads «cF=xS(6.8/
Re^0.89)+1.96/Re^0.5+ +xN (1.18-1/(2500/Re+Re/1100))»; the constant term is «the „constant" term for the Newton range
(10^3 <Re< 10^5)». Written here as

    C_D = 6.8 Re^-0.89 + 1.96 Re^-0.5 + 1.18 - 0.0004 Re / (1 + Re^2 / 2.75·10^6)

(1 / (2500/Re + Re/1100) = 0.0004 Re / (1 + Re^2/2.75·10^6) exactly). The range used is ``RE_CROSS`` = (0.1, 10^5):
Martin's figure draws the line from Re 0.1 and names 10^5 as the top of the Newton range; above 10^5 the function
refuses (the drag crisis is not in the correlation). Below 0.1 it is used as it stands (a thread's element near the
pivot or near a turning point has Re -> 0; the drag there is tiny), and a run reports the share of the work done at Re
outside the range (``share_outside``). Two checks of the correlation against independent sources (tests): Lamb's Oseen
formula at small Re (``cd_lamb``), which it exceeds by 3 % at Re 0.1 and 13 % at Re 0.01 (Lamb's is the leading
asymptotic term; the difference is the band stated there), and White's table value 1.2 for a circular cylinder at Re
>= 10^4 (F. M. White, Fluid Mechanics, 3rd ed., McGraw-Hill, Table 7.2 «Drag of Two-Dimensional Bodies at Re ≥ 10^4»,
elliptical cylinder 1:1, laminar: «1.2»; read on a scan reproduced in C. Wassgren's notes, Purdue ME 309), from which
it lies 8.8 % below at Re 10^4 and 2.1 % below at 10^5 (a rounded table value against a correlation: stated).
Unsteady (oscillating) flow, a thread's twist, fibres and roughness are not in it.

**Lamb's formula** (``cd_lamb``): H. Lamb, Hydrodynamics, 4th ed. (Cambridge 1916), Art. 343, eq. (15), the resistance
per unit length of a cylinder of radius a moving at U, «2πμC = 4πμU / (½ − γ − log (½ka))», k = U / 2nu, «subject ...
to the condition that ka, or Ua/2ν, is to be small»; his check «Thus for ka = 1/10 we find 4·31μU, and, for ka = 1/20,
3·48μU» (both reproduced by the tests). With Re = 2 U a / nu:
C_D = 8 pi / (Re (1/2 - gamma - ln(Re/8))), valid for Re << 1 (refused where its denominator is not positive).

**A thin flat disc broadside** (``CD_DISC``): C_D = 1.17 on its frontal area, F. M. White, Fluid Mechanics, 3rd ed.,
Table 7.3 «Drag of Three-Dimensional Bodies at Re ≥ 10^4», «Disk: ... 1.17» (the same scan). The value is for steady
flow at Re >= 10^4 (``RE_DISC``); below that, and in oscillating flow (where the drag of a plate depends on the
Keulegan-Carpenter number 2 pi X / D of the motion), the constant is a stated model: a run reports the share of the
damper's work done at Re < 10^4 and the Keulegan-Carpenter number. The disc's added mass (8/3) rho a^3 is exact
potential flow and lives in the core (``core.mechanics.oscillators.Disc``).

**Flat plates in oscillating flow** (``KC_PLATES_1958``, ``plate_drag_ratio``): the measured drag of plates fixed
broadside in a sinusoidal current, G. H. Keulegan & L. H. Carpenter, «Forces on cylinders and plates in an oscillating
fluid», J. Res. Natl. Bur. Stand. 60, 423-440 (1958), Table 4 «Plates» (p. 432, read on the page image: run, C_m,
C_d, U_mT/D, U_mD/nu), plates 0.5-3 in wide spanning their basin (2-D) at the period T = 2.075 s (Table 2). Their
text (pp. 432-433): «The coefficient of drag, starting with an unusually large value, 10, decreases rapidly at first
and then gradually for increasing period parameter. The final value is almost identical with that found for steady
flow.»; the abstract: «For the plates the higher values of the drag coefficient are associated with the smaller values
of UmT/D». U_mT/D of a sinusoidal motion of amplitude X is the Keulegan-Carpenter number 2 pi X / D. The plates'
steady value is taken from their own largest period parameters (runs 73 and 74: 1.81 and 2.03 at U_mT/D 118 and 104,
``KC_PLATES_STEADY``). They measured no disc. The disc measurement read for this engine is of a heave plate on a column
below a free surface at the frequency parameter D^2/(nu T) = 62 251 and U_mT/D 0.05-1.2 (K. Thiagarajan & J. Moreno,
J. Mar. Sci. Eng. 8, 622 (2020)), and a review of such data warns that their fits «lack generality and cannot be applied
to other experimental results» (M. Ezoji, N. Shabakhty & L. Tao, Ocean Eng. (2022), p. 9). So the plates' ratio of the
oscillating to the steady drag, at D^2/(nu T) ~ 2-3·10^3, is offered as a band for a disc's (a proxy: 2-D plates, not
discs), never as a law of a disc.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import coded
from lfphys.i18n import T

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("The drag of circular cylinders: a thread in cross-flow and a disc broadside"),
    "statement": T("A long circular cylinder in steady cross-flow: C_D(Re) = 6.8·Re^−0.89 + 1.96·Re^−0.5 + 1.18 − "
                   "1/(2500/Re + Re/1100), the correlation of Sucker & Brauer (1975) as printed by Martin (2002), "
                   "used on 0.1 ≤ Re ≤ 10⁵ (refused above: no drag crisis), with Lamb's Oseen formula 8π/(Re·(½ − γ − "
                   "ln(Re/8))) as its small-Re check; a thin flat disc moving broadside: the constant C_D = 1.17 of "
                   "White's Fluid Mechanics, Table 7.3, for Re ≥ 10⁴."),
    "validity": T("steady flow past a smooth, straight, rigid cylinder (a thread is taken as one: its twist, fibres "
                  "and flexibility are not in the correlation); the correlation is used below Re = 0.1 as it stands "
                  "(it lies 3 % above Lamb's leading term at Re 0.1 and 13 % at Re 0.01), and a run reports the share "
                  "of the drag's work done outside 0.1–10⁵; the disc's constant is a steady-flow value at Re ≥ 10⁴: "
                  "below that Reynolds number and in oscillating flow (its drag depends on the Keulegan–Carpenter "
                  "number) it is a stated model, the run reports both; the original paper of Sucker & Brauer was not "
                  "read (its correlation is quoted from Martin's print)"),
    "basis": [T("G. H. Keulegan & L. H. Carpenter, Forces on cylinders and plates in an oscillating fluid, J. Res. Natl. "
                "Bur. Stand. 60, 423 (1958), Table 4: the drag of flat plates in oscillating flow, a band for a disc's"),
              "Sucker & Brauer, Wärme- und Stoffübertragung 8, 149 (1975), doi:10.1007/BF01681556 (not read; "
              "the correlation as printed by Martin 2002)",
              T("H. Martin, The generalized Lévêque equation and its use to predict heat or mass transfer from fluid "
                "friction, Proc. 20th National Heat Transfer Conference (UIT, Maratea, 2002), pp. 21–29: Fig. 7 and "
                "eq. (18)"),
              T("H. Lamb, Hydrodynamics, 4th ed. (Cambridge 1916), Art. 343, eq. (15): the resistance of a cylinder "
                "by Oseen's method"),
              T("F. M. White, Fluid Mechanics, 3rd ed. (McGraw-Hill), Tables 7.2 and 7.3: a circular cylinder 1.2, a "
                "disc 1.17 at Re ≥ 10⁴ (read on a scan in C. Wassgren's notes, Purdue ME 309)")],
    "conflicts": [T("the drag of a cylinder at Re → 0 is not a law of the core: Stokes's equations have no steady "
                    "solution (Stokes's paradox), Lamb's Oseen formula is only the leading term, and the correlation "
                    "is a fit of measurements and computations with its own error"),
                  T("an oscillating disc or thread is not in steady flow: the measured drag of oscillating bodies "
                    "depends on the Keulegan–Carpenter number, which a quasi-steady C_D does not describe")],
}

#: the range of the cross-flow correlation used here (Martin 2002, Fig. 7 drawn from Re 0.1; the Newton range to 1e5)
RE_CROSS = (0.1, 1.0e5)
#: a disc broadside: White, Fluid Mechanics, 3rd ed., Table 7.3 («Disk: 1.17», Re >= 1e4)
CD_DISC = 1.17
#: the Reynolds number from which White's table holds (its title: «at Re ≥ 10^4»)
RE_DISC = (1.0e4, math.inf)
#: White's Table 7.2: a circular cylinder (elliptical 1:1, laminar) at Re >= 1e4
CD_CYLINDER_WHITE = 1.2
#: Euler's constant (Lamb's gamma)
EULER_GAMMA = 0.57721566490153286

#: Keulegan & Carpenter (1958), Table 4 «Plates»: (run, C_m, C_d, U_mT/D, U_mD/nu) of flat plates fixed broadside in an
#: oscillating current (read on the page image, p. 432; U_mD/nu as printed in units of 10^2)
KC_PLATES_1958 = (
    (42, 1.94, 8.75, 3.8, 11400), (43, 1.74, 8.81, 3.5, 10300), (44, 1.56, 9.76, 2.7, 8000),
    (45, 1.51, 10.21, 2.2, 6500), (46, 1.35, 11.55, 1.7, 5200), (47, 2.28, 5.50, 6.1, 12800),
    (48, 2.12, 7.06, 5.2, 10900), (49, 2.00, 8.01, 4.2, 9000), (50, 1.91, 8.64, 3.4, 7100),
    (51, 1.57, 11.44, 2.1, 4500), (52, 2.22, 5.21, 8.8, 12800), (53, 2.44, 5.48, 7.7, 11200),
    (54, 2.42, 6.31, 6.6, 9500), (55, 2.17, 7.25, 5.3, 7700), (56, 2.16, 8.04, 4.1, 5900),
    (57, 0.95, 4.11, 16.3, 12700), (58, 1.07, 4.28, 13.6, 10600), (59, 2.08, 4.61, 10.3, 8000),
    (60, 2.51, 5.15, 7.5, 5800), (61, 2.14, 3.25, 24.2, 14200), (62, 1.07, 3.94, 19.3, 11300),
    (63, 1.43, 4.09, 14.3, 8400), (64, 2.25, 4.43, 10.5, 6200), (65, 2.45, 3.13, 33.6, 13100),
    (66, 2.10, 3.55, 28.2, 11000), (67, 2.01, 3.68, 22.4, 8700), (68, 1.56, 4.38, 15.4, 6000),
    (69, 3.17, 2.43, 62.2, 13800), (70, 2.88, 2.86, 51.2, 11300), (71, 2.89, 3.06, 41.1, 9100),
    (72, 2.71, 3.36, 29.9, 6600), (73, 4.96, 1.81, 118.2, 11400), (74, 4.09, 2.03, 104.0, 10100),
    (75, 4.00, 2.32, 88.3, 8500), (76, 3.58, 2.45, 74.0, 7200), (77, 3.70, 2.59, 58.6, 5700))
#: the plates' steady drag: their C_d at the largest period parameters (runs 73, 74; «The final value is almost
#: identical with that found for steady flow»)
KC_PLATES_STEADY = (1.81, 2.03)
#: the period parameters U_mT/D the plates were measured at
KC_PLATES_RANGE = (1.7, 118.2)


def plate_drag_ratio(kc_lo: float, kc_hi: float) -> dict | None:
    """The band of a flat plate's drag in oscillating flow over its steady drag from Keulegan & Carpenter's plates
    (``KC_PLATES_1958``) whose U_mT/D lies in [kc_lo, kc_hi]: the least C_d over the larger steady value and the
    largest C_d over the smaller (``KC_PLATES_STEADY``), with the runs and the U_mT/D they cover. None when no plate was
    measured in that range (below U_mT/D 1.7 their drag is not known; it rose as U_mT/D fell)."""
    if not (math.isfinite(kc_lo) and math.isfinite(kc_hi) and 0 < kc_lo <= kc_hi):
        raise ValueError(T("the range of the period parameter must be finite and increasing, from > 0"))
    rows = [r for r in KC_PLATES_1958 if kc_lo <= r[3] <= kc_hi]
    if not rows:
        return None
    cd = [r[2] for r in rows]
    return {"lo": min(cd) / KC_PLATES_STEADY[1], "hi": max(cd) / KC_PLATES_STEADY[0], "cd": (min(cd), max(cd)),
            "runs": [r[0] for r in rows], "kc": (min(r[3] for r in rows), max(r[3] for r in rows))}


def cd_cross(re):
    """C_D of a long circular cylinder in steady cross-flow at Re = U d / nu (> 0, <= 1e5; scalars or arrays):
    Sucker & Brauer's correlation as printed by Martin (2002) (module docstring). Above 1e5: refused
    (``drag_cylinder.re_range``)."""
    r = np.asarray(re, float)
    if np.any(~np.isfinite(r)) or np.any(r <= 0.0):
        raise ValueError(T("the drag correlation needs a Reynolds number > 0"))
    if np.any(r > RE_CROSS[1]):
        raise coded(ValueError(T("Reynolds number {re:.4g} is above the cylinder correlation's range (≤ {max:.3g}): "
                                 "the drag crisis is not in it", re=float(np.max(r)), max=RE_CROSS[1])),
                    "drag_cylinder.re_range")
    out = 6.8 * r ** -0.89 + 1.96 * r ** -0.5 + 1.18 - 0.0004 * r / (1.0 + r * r / 2.75e6)
    return float(out) if out.ndim == 0 else out


def cd_lamb(re):
    """Lamb's Oseen formula for a cylinder (Hydrodynamics 1916, Art. 343, eq. (15)) as a drag coefficient on the
    diameter: C_D = 8 pi / (Re (1/2 - gamma - ln(Re/8))), for small Re (refused where the denominator is <= 0, Re >=
    8 exp(1/2 - gamma) = 7.41)."""
    r = np.asarray(re, float)
    den = 0.5 - EULER_GAMMA - np.log(r / 8.0)
    if np.any(~np.isfinite(r)) or np.any(r <= 0.0) or np.any(den <= 0.0):
        raise ValueError(T("Lamb's formula needs 0 < Re < 7.41 (it holds only for Re ≪ 1)"))
    out = 8.0 * math.pi / (r * den)
    return float(out) if out.ndim == 0 else out


def lamb_resistance(ka: float) -> float:
    """Lamb's resistance per unit length in units of mu U: 4 pi / (1/2 - gamma - ln(ka/2)), ka = U a / (2 nu) (his
    check values: 4.31 at ka = 1/10, 3.48 at ka = 1/20)."""
    return 4.0 * math.pi / (0.5 - EULER_GAMMA - math.log(0.5 * ka))


def cd_disc(re=None):
    """C_D of a thin flat disc broadside: the constant ``CD_DISC`` (White, Table 7.3, Re >= 1e4). ``re`` (optional) is
    only checked to be positive: the constant is used at every Re, and a run reports the share of the work done
    below ``RE_DISC``."""
    if re is not None:
        r = np.asarray(re, float)
        if np.any(~np.isfinite(r)) or np.any(r <= 0.0):
            raise ValueError(T("the drag correlation needs a Reynolds number > 0"))
        return np.full(r.shape, CD_DISC) if r.ndim else CD_DISC
    return CD_DISC
