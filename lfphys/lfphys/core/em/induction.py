# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Quasi-static induction by permanent magnets: their vector potential, the flux linkage of turns and windings, the
EMF and the force on a moving or turning magnet, eddy currents in a conducting wall and in a ring, the energy ledger
(AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §1.2, §4.1, step E-IND; the sources and the checks:
``lfphys/sources/induction_2026-12-23.md``).

**Magnets** (``Cylinder``, ``Sphere``). A uniformly magnetised body (magnetisation M along its axis, µ₀M = B_r, the
remanence: an *idealisation*, below) has no volume current and the surface current K = M × n̂: a cylinder (a ring
magnet: an outer and an inner sheet) is a current sheet of K = B_r/µ₀ on its side, a sum of coaxial circular loops. The
vector potential of one loop of radius R and current I at (r, z) is azimuthal,

    A_φ = (µ₀I/πk) √(R/r) [(1 − k²/2) K(k²) − E(k²)],   k² = 4Rr/((R + r)² + z²),

computed without cancellation by the descending Landen transformation: with k' the complementary modulus and k₁ = (1 −
k')/(1 + k'), (1 − k²/2)K − E = (1 + k')(k₁²/3) R_D(0, 1 − k₁², 1) (Carlson's R_D, DLMF 19.25.1 and the Landen step DLMF
19.8.12), so that A_φ = 8µ₀I R² r R_D/(3π D^{3/2} (1 + k')³), D = (R + r)² + z², exact also on the axis and far away
(where the bracket itself cancels to 10⁻¹⁰ of its terms). The sheet's A_φ is the integral of the loops along the magnet
by Gauss–Legendre on panels no longer than twice the distance of the nearest field point from the sheet (so the
integrand's complex singularities, at that distance, leave the rule's error below 10⁻¹²), and its radial field exactly,
with no quadrature: B_r = −∂A_φ/∂z, and the derivative of the loops' integral along z is the difference of the two end
loops, B_r(r, z) = K [A_loop(r, z − h/2) − A_loop(r, z + h/2)]. A sphere's field outside is exactly a dipole's, m =
(4π/3)R³M. A cylinder magnetised across its axis (``DiametricCylinder``, the magnet a generator spins about its own
axis) carries K = M × n̂ on its whole surface: M sin φ along the axis on the side and ∓M ŷ on the end faces (M is
tangential to them: the faces' currents close the side's, without them the distribution would not be divergence-free
and its flux would be half the true one); grouped by x = a cos φ they are plane rectangles whose four straight sides'
A is in closed form, integrated over φ by Gauss–Legendre panels.

B itself, all its components, on and off the axis, near and far, inside the magnet too (AB3, step E-MAG-A, for
``core.em.magnetic_field``): ``loop_B``, ``sheet_B`` (the sheet's B_z by Bulirsch's ``cel``), ``segment_B`` and the
bodies' ``B_rz``, ``B_local``, in closed form; the flux linkages above do not use them.

**Turns and windings** (``Winding``). A turn is a closed path in a plane normal to the coil's axis: a circle, a square
with sharp corners, or a «wound» turn (straight sides of a square former of half-side p at the offset d, corners of
radius d, as LD's coils are described in ``theories.models.iron_core.LD_WINDING``); its flux is the line integral ∮A·dl
by Gauss–Legendre on each side and corner, the A of the magnet in any pose (its centre and the direction of its axis). A
winding of N turns is uniform over its thickness (the offset d from 0 to t) and its axial length ℓ; its flux linkage is
N times the mean flux of its turns (Gauss–Legendre in d and z). For a magnet on the coil's axis the derivative dΨ/dz is
again exact: ∮ B_r φ̂·dl with the exact B_r. A second, independent method for any pose is the reciprocity Ψ = (1/I_c)
∫_magnet M·B_c dV with B_c of the winding's square turns by Biot–Savart for straight segments (``reciprocal_linkage``).

**Linkage tables** (``LinkageTable``, ``axial_table``, ``rotation_table``). Ψ(z) of a magnet moved along the axis on a
grid, with dΨ/dz exact at the nodes, interpolated by cubic Hermite polynomials (Ψ is C¹, and the EMF −Ψ'(z)v and the
force iΨ'(z) use the same derivative, so the interpolated system conserves energy exactly); Ψ(θ) of a magnet turned
about a line normal to the coil's axis, periodic, interpolated trigonometrically: an axial ``Cylinder`` tumbling about
a diameter, or a ``DiametricCylinder`` spinning about its own axis (then Ψ(θ) = Ψ(0) cos θ exactly for a square
coil's symmetry lines). The table's error is measured, not assumed: the quadrature's by the same nodes at doubled
orders (the winding's and the magnet's), the interpolation's by direct values at the midpoints.

**Motion** (``move``). One ODE for the body (a mass, or a moment of inertia for a turning magnet, along its coordinate
s), the coil's current in a series loop of resistance R and inductance L (the coil's own and a load's) and the wall's
eddy drag: m dv/dt = i ∂Ψ/∂s − K(s) v + m g_s + F_ext(t, s, v), L di/dt + R i = −(∂Ψ/∂s) v, ds/dt = v, by DOP853 with
the energy ledger as integrated states: ½mv² − m g_s s + ½Li² + ∫Ri² dt + ∫K v² dt − ∫F_ext v dt = constant (the force
on the magnet from the coil's current, i ∂Ψ/∂s, follows from the coenergy ½Li² + Ψ(s)i of a rigid magnet and a coil; Ψ'
i v is the power the moving magnet gives the coil). The same body inside any circuit of ``theories.approx.circuits`` is
the element ``theories.approx.induction_circuit.MagnetCoil`` (the second method).

**Eddy currents in a wall** (``wall_drag``). An axisymmetric conducting wall (a tube from r_in to r_out, any length)
round a magnet moving along the axis at speed v: E_φ = −∂A_φ/∂t = −v B_r, J = σE, so the wall's force on the magnet is
−K v with K = σ ∫∫ 2πr B_r² dr dz (= σ ∫∫ (∂Φ/∂z)²/(2πr) dr dz, Φ the flux through the circle of radius r), the
dissipated power K v². Closed forms for a dipole: K = 45µ₀²m²σ(r_in⁻³ − r_out⁻³)/3072 for any thickness,
45µ₀²m²σw/(1024a⁴) for a thin wall of radius a (``dipole_wall_drag``). **A ring** (``ring_resistance``,
``ring_inductance``): R = 2πa/(σA), the low-frequency self-inductance µ₀a(ln(8a/g) − 2) with g the geometric mean
distance of its section from itself (a circle of radius b: g = b e^{−1/4}, so µ₀a(ln(8a/b) − 7/4); a rectangle:
Maxwell's closed form).

**Lenz's rings** (``bar_ring_pose``, ``bar_ring_flux``, ``bar_ring_table``, ``move_ring_on_bar``). A ring on a bar
pivoted about a vertical axis is the moving body; the magnet is moved by a hand on a prescribed path along the ring's
axis line. The flux Φ(α, y) through the ring at the bar's angle α (the ring both carried along its arc and tilted) and
the magnet's position y, tabulated and interpolated by a bicubic spline; I dω/dt = i ∂Φ/∂α − cω, L di/dt + Ri =
−∂Φ/∂α ω − ∂Φ/∂y v; the ledger in the lab frame ½Iω² + ½Li² + ∫Ri² + ∫cω² = the hand's work ∫(−i ∂Φ/∂y)v dt. A
cut ring (R = ∞) carries no current (its gap's capacitance neglected).

**Idealisations, stated.** Quasi-static fields (no retardation: sizes ≪ c × times). A rigid, uniform magnetisation: µ₀M
= B_r, the recoil permeability (µ_rec ≈ 1.05 for sintered NdFeB, *estimate*) and the magnet's own demagnetising field
neglected (they lower µ₀M below B_r by about χ·N_d, ~1–2 % for a cylinder of length/diameter 2–1, *estimate*, inside the
band of B_r a seller prints) and no spread of magnetisation in the body. Non-magnetic conductors (µ = µ₀: copper,
aluminium, the coils). The wall's eddy currents without their own field: valid while the magnetic Reynolds number µ₀σvw
≪ 1 (computed per point by ``magnetic_reynolds``: a world checks it; their reaction would lower the braking by a
relative amount of that order, *estimate*), a uniform σ, the tube perfectly round and coaxial. A coil's turns as closed
paths (no helix's pitch, no leads), its current uniform over its section; a ring's current uniform over its section (low
frequency: the skin depth larger than the section; a world checks δ = √(2/(ωµ₀σ)) against it); a bar's pivot friction,
if any, viscous."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import constants as sc
from scipy.special import elliprd

from ...codes import coded
from ...i18n import T

__all__ = ["loop_A", "loop_B", "cel", "sheet_B", "segment_B",
           "Loop", "Cylinder", "DiametricCylinder", "Sphere", "Winding", "flux_linkage", "dlinkage_dz",
           "reciprocal_linkage", "LinkageTable", "axial_table", "rotation_table", "move", "wall_drag",
           "dipole_wall_drag", "magnetic_reynolds", "ring_resistance", "ring_inductance", "gmd_circle",
           "gmd_rectangle", "solenoid_axis_field", "dipole_flux", "bar_ring_pose", "bar_ring_flux", "BarRingTable",
           "bar_ring_table", "move_ring_on_bar"]

ABOUT = {
    "layer": "core", "kind": "law",
    "title": T("Quasi-static induction by permanent magnets: flux linkage, EMF, force, eddy currents"),
    "statement": T("Uniformly magnetised cylinders (and rings) as current sheets K = B_r/µ₀, diametrically "
                   "magnetised cylinders as their side's and faces' currents K = M × n, spheres as dipoles; the "
                   "vector potential of circular loops by complete elliptic integrals (the Landen form, no "
                   "cancellation), the sheet's by Gauss–Legendre and its radial field exactly; the flux through "
                   "circular, square and wound turns as ∮A·dl for a magnet in any pose, a winding's flux linkage, "
                   "its derivative along the axis exactly, the reciprocity integral ∫M·B_coil dV as the second "
                   "method; linkage tables Ψ(z) and Ψ(θ) (a magnet tumbling or spinning) with their measured errors; "
                   "one ODE for the body, the coil's current and a wall's eddy drag (EMF −dΨ/dt, force i ∂Ψ/∂s) "
                   "with the energy ledger; the eddy drag K = σ∫∫2πr B_r² dr dz of an axisymmetric wall and its "
                   "dipole closed forms; a ring's resistance and self-inductance; Lenz's rings: a ring on a pivoted "
                   "bar turned by its current while a hand moves the magnet, with the ledger in the lab frame."),
    "validity": T("quasi-static fields; rigid uniform magnetisation µ₀M = B_r (recoil permeability and the "
                  "demagnetising field neglected: about 1–2 % of B_r for a sintered NdFeB cylinder, an estimate, "
                  "inside a seller's band of B_r); non-magnetic conductors; the wall's eddy currents without their "
                  "own field (magnetic Reynolds number µ₀σvw ≪ 1, computed per point by magnetic_reynolds); turns as "
                  "closed plane paths "
                  "(no pitch, no leads) with a uniform current over the winding; a ring's self-inductance to first "
                  "order in its section (relative error of order (b/a)² ln(a/b)) and its current uniform over the "
                  "section (the skin depth larger than it); a cut ring carries no current; a bar's pivot friction "
                  "viscous"),
    "basis": ["NIST DLMF §19.8 (Landen), §19.25, §19.36 (Carlson's R_D)",
              "Maxwell, A Treatise on Electricity and Magnetism (1873), §701 (coaxial circles; named, not read)",
              "Jackson, Classical Electrodynamics, 3rd ed. (1999), §5.5 (the loop's A_φ), §5.8 (the magnetised "
              "body's surface current; named, not read)",
              "Levin, da Silveira & Rizzato, Am. J. Phys. 74, 815 (2006), arXiv:physics/0603270 (a measured fall)",
              T("closed forms: the dipole's thin- and thick-wall eddy drag, a finite solenoid's axial field, a "
                "ring's resistance and inductance from the geometric mean distance")],
    "conflicts": [],
}

MU0 = sc.mu_0


def _bad(text, **data):
    return coded(ValueError(text), "induction.bad_input", **data)


def _pos(name, v, zero=False):
    v = float(v)
    if not (math.isfinite(v) and (v >= 0 if zero else v > 0)):
        raise _bad(T("induction: {name} = {value} must be finite and {rule}", name=name, value=v,
                     rule="≥ 0" if zero else "> 0"))
    return v


# ======================================================================================================================
# one circular loop
# ======================================================================================================================

def loop_A(R, r, z, I=1.0):
    """A_φ (T·m) of a circular loop of radius R and current I (counter-clockwise about +z) at (r, z) relative to its
    centre: 8µ₀IR²r R_D(0, 1 − k₁², 1)/(3π D^{3/2}(1 + k')³) (the module's docstring), exact from the axis to infinity;
    infinite on the wire itself (r = R, z = 0)."""
    R = np.asarray(R, float)
    r = np.abs(np.asarray(r, float))
    z = np.asarray(z, float)
    D = (R + r) ** 2 + z * z
    kp = np.sqrt(((R - r) ** 2 + z * z) / D)
    k1 = 4.0 * R * r / (D * (1.0 + kp) ** 2)
    m1 = k1 * k1
    with np.errstate(divide="ignore", invalid="ignore"):
        rd = elliprd(0.0, 1.0 - m1, 1.0)
    return 8.0 * MU0 * I * R * R * r * rd / (3.0 * math.pi * D ** 1.5 * (1.0 + kp) ** 3)


# ---- B of loops and of cylindrical current sheets, on and off the axis, near and far (AB3 step E-MAG-A)

#: beyond this many circumscribed radii of a source its exterior zonal harmonics take over from the closed form, whose
#: terms cancel there (10⁻¹³ lost at 8 radii, all the digits at 10⁵)
_FAR = 8.0
_L_OUT = 21               # the exterior harmonics' last degree: (1/8)^21 = 1e-19 of the dipole


def _hyp_poly(a, b, c, lead, n=28):
    """Coefficients (highest first) of lead · ₂F₁(a, b; c; m) to mⁿ: 10⁻¹⁶ for m ≤ 1/4."""
    v = [lead]
    for k in range(n):
        v.append(v[-1] * (a + k) * (b + k) / ((c + k) * (k + 1)))
    return np.array(v[::-1])


_C_POLY = _hyp_poly(1.5, 1.5, 3.0, math.pi / 16)            # C(m) = ∫ sin²θ cos²θ/Δ³ dθ over [0, π/2], Δ² = 1 − m sin²θ
_S_POLY = _hyp_poly(1.5, 2.5, 3.0, 3 * math.pi / 16)        # S(m) = ∫ sin⁴θ/Δ³ dθ


def _loop_terms(R, r, z):
    """The factors of a loop's field: (D, d, m, 1 − m, K, E), D, d = (R ± r)² + z², m = 4Rr/D."""
    from scipy.special import ellipe, ellipkm1
    zz = z * z
    D = (R + r) ** 2 + zz
    d = (R - r) ** 2 + zz
    m, m1 = np.minimum(4.0 * R * r / D, 1.0), d / D    # beside the wire 4Rr/D can round to above 1
    return D, d, m, m1, ellipkm1(m1), ellipe(m)


def _loop_a(R, r, z):
    """A_φ/(µ₀I) of a loop, R m C(m)/(π√D), C = [(2 − m)K − 2E]/m² or its series for m < 1/4 (``loop_A`` by faster
    functions; 10⁻¹³)."""
    D, d, m, m1, K, E = _loop_terms(R, r, z)
    with np.errstate(divide="ignore", invalid="ignore"):
        C = np.where(m < 0.25, np.polyval(_C_POLY, np.minimum(m, 0.25)), ((2.0 - m) * K - 2.0 * E) / (m * m))
    return R * m * C / (math.pi * np.sqrt(D))


def _loop_b(R, r, z):
    """(B_r, B_z)/(µ₀I) of a loop by its closed form (``loop_B`` says how), without the far branch."""
    D, d, m, m1, K, E = _loop_terms(R, r, z)
    q = np.sqrt(D)
    with np.errstate(divide="ignore", invalid="ignore"):
        S = np.where(m < 0.25, np.polyval(_S_POLY, np.minimum(m, 0.25)),
                     2.0 * ((1.0 - 0.5 * m) * E / m1 - K) / (m * m))
        Bz = (K + ((R - r) * (R + r) - z * z) / d * E) / (2.0 * math.pi * q)
    return 4.0 * R * R * r * z * S / (math.pi * D * D * q), Bz


def _outer_coefficients(R, z0, weight, unit):
    """b_l, l = 1 … ``_L_OUT``, of the exterior scalar potential Φ/µ₀ = Σ b_l (unit/s)^{l+1} P_l(cos θ) of circular
    loops (radii R, places z0 on the axis, currents ``weight``), lengths in ``unit``: from the axis field µ₀IR²/2 (R² +
    (z − z₀)²)^{−3/2} by the generating function of the Gegenbauer polynomials C_n^{3/2} = P′_{n+1}."""
    R, z0 = np.asarray(R, float) / unit, np.asarray(z0, float) / unit
    q = R * R + z0 * z0
    g = [np.ones_like(q), 3.0 * z0]
    for n in range(2, _L_OUT):
        g.append(((2 * n + 1) * z0 * g[-1] - (n + 1) * q * g[-2]) / n)
    return np.array([float(np.sum(weight * R * R * g[ell - 1])) / (2.0 * (ell + 1)) for ell in range(1, _L_OUT + 1)])


def _outer_field(b, unit, r, z):
    """(B_r, B_z, A_φ/r)/µ₀ of the exterior harmonics ``b`` (``_outer_coefficients``), unit/s ≤ 1/``_FAR``."""
    s = np.hypot(r, z)
    c, sn, t = z / s, r / s, unit / s
    p0, p1 = np.ones_like(c), c                       # P_{l−1}, P_l
    d0, d1 = np.zeros_like(c), np.ones_like(c)        # their derivatives
    Br = Bz = Ar = 0.0
    tl = t * t
    for ell in range(1, len(b) + 1):
        p0, p1 = p1, ((2 * ell + 1) * c * p1 - ell * p0) / (ell + 1)
        d0, d1 = d1, (d1 * c + (ell + 1) * p0)        # P′_{l+1} = c P′_l + (l + 1) P_l
        Ar = Ar + b[ell - 1] / ell * d0 * tl
        tl = tl * t
        Bz = Bz + (ell + 1) * b[ell - 1] * p1 * tl
        Br = Br + b[ell - 1] * d1 * tl
    return Br * sn / unit, Bz / unit, Ar / s


def loop_B(R: float, r, z, I=1.0):
    """(B_r, B_z) in T of a circular loop of radius R and current I (counter-clockwise about +z) at (r, z) from its
    centre, r ≥ 0:

        B_r = 4µ₀IR² r z S(m)/(π D^{5/2}),   B_z = µ₀I/(2π√D) [K(m) + (R² − r² − z²)/d · E(m)],

    D, d = (R ± r)² + z², m = 4Rr/D, S(m) = ∫₀^{π/2} sin⁴θ (1 − m sin²θ)^{−3/2} dθ = 2[(1 − m/2)E/(1 − m) − K]/m² (the
    series of ₂F₁(3/2, 5/2; 3; m) for m < 1/4, where the bracket cancels), so B_r keeps its digits down to the axis (the
    usual form, ``Loop.B_r``, loses them as 10⁻¹⁶/m²). Beyond 8 R the exterior zonal harmonics. Infinite on the wire."""
    r, z = np.broadcast_arrays(np.asarray(r, float), np.asarray(z, float))
    far = r * r + z * z > (_FAR * R) ** 2
    if far.any():
        near = ~far
        Br, Bz = np.empty(r.shape), np.empty(r.shape)
        Br[near], Bz[near] = _loop_b(R, r[near], z[near])
        Br[far], Bz[far], _ = _outer_field(_outer_coefficients(R, 0.0, 1.0, R), R, r[far], z[far])
    else:
        Br, Bz = _loop_b(R, r, z)
    return MU0 * I * Br, MU0 * I * Bz


def cel(kc, p, a, b):
    """Bulirsch's complete elliptic integral ∫₀^{π/2} (a cos²θ + b sin²θ)/((cos²θ + p sin²θ) √(cos²θ + k_c² sin²θ)) dθ
    for k_c ≠ 0, p > 0, broadcast (Numer. Math. 13, 305 (1969); Derby & Olbert 2010 write the sheet's field by it)."""
    kc, p, a, b = np.broadcast_arrays(*(np.asarray(v, float) for v in (kc, p, a, b)))
    k, em = np.abs(kc), 1.0
    p = np.sqrt(p)
    b = b / p
    f, a = a, a + b / p
    g = k / p
    b = 2.0 * (b + f * g)
    p = g + p
    g, em = em, k + em
    kk = k
    with np.errstate(invalid="ignore"):
        for _ in range(40):                            # quadratic: 5 or 6 rounds unless k_c < 1e-10
            if np.all(np.abs(g - k) <= 1e-8 * g):
                break
            k = 2.0 * np.sqrt(kk)
            kk = k * em
            f, a = a, a + b / p
            g = kk / p
            b = 2.0 * (b + f * g)
            p = g + p
            g, em = em, k + em
    return (0.5 * math.pi) * (b + a * em) / (em * (em + p))


def _sheet_b(a, h, r, z):
    """(B_r, B_z)/(µ₀K) of a cylindrical sheet by its closed form (``sheet_B``), without the far branch; every argument
    broadcasts (a thick winding is many radii a)."""
    z1, z2 = z + 0.5 * h, z - 0.5 * h
    g = (a - r) / (a + r)
    g2 = np.maximum(g * g, 1e-60)                      # on the sheet itself (g = 0): the mean of both sides
    S = 0.0
    for zs, sign in ((z1, 1.0), (z2, -1.0)):
        q2 = zs * zs + (a + r) ** 2
        S = S + sign * zs / np.sqrt(q2) * cel(np.sqrt((zs * zs + (a - r) ** 2) / q2), g2, 1.0, g)
    return _loop_a(a, r, z2) - _loop_a(a, r, z1), a / (math.pi * (a + r)) * S


def _sheet_a(a, h, r, z):
    """A_φ/(µ₀K r) of a cylindrical sheet: F(z + h/2) − F(z − h/2), F(ζ) = (a²ζ/4π) ∮ sin²φ dφ/(s²√(s² + ζ²)), s² = a² +
    r² − 2ar cos φ: complete elliptic integrals, F = 4a²ζ/(π(a + r)²√D) [D(m) − γ² cel(k_c, γ², 0, 1)]/(1 − γ²), γ = (a
    − r)/(a + r); for r below a/10 or above 10a, where 1 − γ² cancels, the trapezoid rule on 16 points (its error is
    (r/a)^16)."""
    g = (a - r) / (a + r)
    g2 = np.maximum(g * g, 1e-60)
    thin = np.minimum(a, r) < 0.1 * np.maximum(a, r)
    c = np.cos(math.pi * (np.arange(8) + 0.5) / 8.0)
    s2 = (a * a + r * r)[..., None] - (2.0 * a * r)[..., None] * c
    w = (1.0 - c * c) / s2
    out = 0.0
    for zs, sign in ((z + 0.5 * h, 1.0), (z - 0.5 * h, -1.0)):
        q2 = zs * zs + (a + r) ** 2
        kc = np.sqrt((zs * zs + (a - r) ** 2) / q2)
        with np.errstate(divide="ignore", invalid="ignore"):
            J = (cel(kc, 1.0, 0.0, 1.0) - g2 * cel(kc, g2, 0.0, 1.0)) / (1.0 - g2)
        F = 4.0 * a * a * zs / (math.pi * (a + r) ** 2 * np.sqrt(q2)) * J
        trapezoid = a * a * zs / 16.0 * np.sum(w / np.sqrt(s2 + (zs * zs)[..., None]), -1)
        out = out + sign * np.where(thin, trapezoid, F)
    return out


def _sheet_far(a, h):
    """(b, unit) of the exterior harmonics of a sheet of unit K."""
    x, w = _gl(12)                                     # exact: polynomials of degree ≤ 20 in the loops' places
    unit = math.hypot(a, 0.5 * h)
    return _outer_coefficients(a, 0.5 * h * x, 0.5 * h * w, unit), unit


def _sheet(a, h, r, z, potential=False):
    """(B_r, B_z) and, with ``potential``, A_φ/r of a sheet of µ₀K = 1 T anywhere (the closed forms, far away the
    harmonics)."""
    r, z = np.broadcast_arrays(np.asarray(r, float), np.asarray(z, float))
    far = r * r + z * z > _FAR ** 2 * (a * a + 0.25 * h * h)
    if not far.any():
        return _sheet_b(a, h, r, z) + ((_sheet_a(a, h, r, z),) if potential else ())
    near = ~far
    out = [np.empty(r.shape) for _ in range(3 if potential else 2)]
    parts = _sheet_b(a, h, r[near], z[near]) + ((_sheet_a(a, h, r[near], z[near]),) if potential else ())
    b, unit = _sheet_far(a, h)
    for o, n, f in zip(out, parts, _outer_field(b, unit, r[far], z[far])):
        o[near], o[far] = n, f
    return tuple(out)


def sheet_B(a: float, h: float, r, z, K: float = 1.0 / MU0):
    """(B_r, B_z) in T of a cylindrical current sheet (an ideal solenoid) of radius a, length h and K A/m round it, at
    (r, z) from its centre, inside and outside: with ζ± = z ± h/2,

        B_r = A_loop(r, ζ−) − A_loop(r, ζ+) per ampere × K,
        B_z = (µ₀K/π) a/(a + r) Σ± ±ζ±/√(ζ±² + (a + r)²) · cel(k±, γ², 1, γ),   γ = (a − r)/(a + r),

    k±² = (ζ±² + (a − r)²)/(ζ±² + (a + r)²) (N. Derby and S. Olbert, Am. J. Phys. 78, 229 (2010), arXiv:0909.3880;
    Bulirsch's ``cel``). On the sheet (r = a, |z| < h/2) B_z is the mean of its two sides, which differ by µ₀K; on its
    two edges B_r is infinite. An axially magnetised cylinder is this sheet with µ₀K = B_r (its default here: 1 T)."""
    Br, Bz = _sheet(a, h, r, z)
    return MU0 * K * Br, MU0 * K * Bz


def solenoid_axis_field(radius: float, length: float, Br: float, z):
    """B_z (T) on the axis of a uniformly magnetised cylinder (a current sheet of K = B_r/µ₀) at z from its centre:
    (B_r/2)[(z + h/2)/√((z + h/2)² + a²) − (z − h/2)/√((z − h/2)² + a²)]."""
    z = np.asarray(z, float)
    h, a = length, radius
    return 0.5 * Br * ((z + h / 2) / np.hypot(z + h / 2, a) - (z - h / 2) / np.hypot(z - h / 2, a))


def dipole_flux(m: float, radius, z):
    """The flux (Wb) of a point dipole m (A m², on the axis) through a coaxial circle of radius a at axial distance z:
    µ₀ m a²/(2 (a² + z²)^{3/2})."""
    a = np.asarray(radius, float)
    z = np.asarray(z, float)
    return MU0 * m * a * a / (2.0 * (a * a + z * z) ** 1.5)


# ======================================================================================================================
# magnets
# ======================================================================================================================

_GL16 = np.polynomial.legendre.leggauss(16)
_MAX_PANELS = 400          # a field point closer than h/800 (a cylinder) or πa/800 (a diametric one) is refused


class Cylinder:
    """A uniformly magnetised cylinder (axis along its own +z, centred at its origin; M along +z: the north pole at
    z = +h/2): radius a, length h, remanence B_r (µ₀M, T; negative: magnetised along −z), optionally an axial bore of
    radius b (a ring magnet: a second sheet of
    −K at b). ``A_phi``, ``B_r`` in its own frame (r, z); ``moment`` M·V."""

    def __init__(self, radius: float, length: float, Br: float, inner_radius: float = 0.0):
        self.a = _pos(T("the magnet's radius"), radius)
        self.h = _pos(T("the magnet's length"), length)
        self.b = _pos(T("the magnet's inner radius"), inner_radius, zero=True)
        if not self.b < self.a:
            raise _bad(T("induction: a ring magnet's inner radius must be below its outer radius"))
        if not (math.isfinite(Br) and Br != 0.0):
            raise _bad(T("induction: the remanence must be finite and non-zero"))
        self.Br = float(Br)
        self.K = self.Br / MU0
        self.volume = math.pi * (self.a ** 2 - self.b ** 2) * self.h
        self.moment = self.K * self.volume

    def sheets(self):
        out = [(self.a, self.K)]
        if self.b > 0:
            out.append((self.b, -self.K))
        return out

    def _panels(self, r, z, R, scale=1):
        """Panels along the sheet of radius R: none longer than twice the nearest point's distance from it (× ``scale``,
        the doubled order of a check); refused closer than h/800 to the sheet (400 panels), where the rule's error
        bound is not reached."""
        d = np.hypot(r - R, np.maximum(0.0, np.abs(z) - self.h / 2))
        dmin = float(np.min(d)) if d.size else self.h
        if not dmin > 1e-9 * self.h:
            raise coded(ValueError(T("induction: a field point lies on the magnet's surface current")),
                        "induction.inside_source")
        need = math.ceil(self.h / (2.0 * dmin))
        if need > _MAX_PANELS:
            raise coded(ValueError(T("induction: a field point lies closer than {d} m to a magnet's surface current, "
                                     "where its quadrature does not reach the stated accuracy", d=self.h / 800)),
                        "induction.inside_source")
        return int(max(1, need)) * int(scale)

    def A_phi(self, r, z, scale: int = 1):
        """A_φ (T m) at (r, z) in the magnet's frame (Gauss–Legendre panels along each sheet; ``scale`` multiplies
        their number)."""
        r = np.asarray(r, float)
        z = np.asarray(z, float)
        x, w = _GL16
        out = np.zeros(np.broadcast(r, z).shape)
        for R, K in self.sheets():
            P = self._panels(r, z, R, scale)
            edges = np.linspace(-self.h / 2, self.h / 2, P + 1)
            for z0, z1 in zip(edges[:-1], edges[1:]):
                zs = 0.5 * (z0 + z1) + 0.5 * (z1 - z0) * x
                ws = 0.5 * (z1 - z0) * w
                for zj, wj in zip(zs, ws):
                    out = out + (K * wj) * loop_A(R, r, z - zj)
        return out

    def B_r(self, r, z):
        """B_r (T) at (r, z) in the magnet's frame, exactly: K [A_loop(r, z − h/2) − A_loop(r, z + h/2)] per sheet."""
        r = np.asarray(r, float)
        z = np.asarray(z, float)
        out = 0.0
        for R, K in self.sheets():
            out = out + K * (loop_A(R, r, z - self.h / 2) - loop_A(R, r, z + self.h / 2))
        return out

    def B_rz(self, r, z):
        """(B_r, B_z) in T at (r, z) in the magnet's frame, r ≥ 0, inside the magnet too (B, not H), in closed form
        (``sheet_B``); on the side itself B_z is the mean of its two sides' values, on the edges infinite."""
        out = [np.zeros(np.broadcast(r, z).shape) for _ in range(2)]
        for R, K in self.sheets():
            for o, v in zip(out, _sheet(R, self.h, r, z)):
                o += MU0 * K * v
        return tuple(out)

    def mass(self, density: float) -> float:
        return _pos(T("the density"), density) * self.volume


class Loop:
    """A circular current loop (a filament: radius R, current I, counter-clockwise about its +z): ``A_phi`` by
    ``loop_A``; ``B_r`` = µ₀Iz/(2πr√D) [−K(k²) + (R² + r² + z²)/((R − r)² + z²) E(k²)] (the leading term
    3µ₀IR²rz/(4(R² + z²)^{5/2}) where k² < 10⁻⁶, against the bracket's cancellation); a source for the checks."""

    def __init__(self, radius: float, current: float = 1.0):
        self.R = self.a = _pos(T("the loop's radius"), radius)
        self.I = float(current)
        self.h = 0.0
        self.moment = self.I * math.pi * self.R ** 2

    def A_phi(self, r, z, scale: int = 1):
        """A_φ (T m) in closed form (``scale`` accepted for the common interface: nothing to refine)."""
        return loop_A(self.R, r, z, self.I)

    def B_r(self, r, z):
        from scipy.special import ellipe, ellipk
        r = np.abs(np.asarray(r, float))
        z = np.asarray(z, float)
        R = self.R
        D = (R + r) ** 2 + z * z
        m = 4 * R * r / D
        with np.errstate(divide="ignore", invalid="ignore"):
            full = (MU0 * self.I * z / (2 * math.pi * r * np.sqrt(D))
                    * (-ellipk(m) + (R * R + r * r + z * z) / ((R - r) ** 2 + z * z) * ellipe(m)))
        lead = 3 * MU0 * self.I * R * R * r * z / (4 * (R * R + z * z) ** 2.5)
        return np.where(m < 1e-6, lead, full)

    def B_rz(self, r, z):
        """(B_r, B_z) in T at (r, z), r ≥ 0 (``loop_B``: exact on the axis and far away too)."""
        return loop_B(self.R, r, z, self.I)


class Sphere:
    """A uniformly magnetised sphere of radius R and remanence B_r (µ₀M): outside, exactly a dipole m = (4π/3)R³M."""

    def __init__(self, radius: float, Br: float = None, moment: float = None):
        self.R = _pos(T("the sphere's radius"), radius)
        self.volume = 4.0 / 3.0 * math.pi * self.R ** 3
        if (Br is None) == (moment is None):
            raise _bad(T("induction: a sphere needs either its remanence or its moment"))
        self.moment = float(moment) if moment is not None else float(Br) / MU0 * self.volume
        self.Br = MU0 * self.moment / self.volume
        if not (math.isfinite(self.moment) and self.moment != 0.0):
            raise _bad(T("induction: the remanence must be finite and non-zero"))

    def _outside(self, r, z):
        if np.any(np.hypot(r, z) < self.R * (1 - 1e-12)):
            raise coded(ValueError(T("induction: a field point lies inside the sphere (only its outside field is "
                                     "the dipole's)")), "induction.inside_source")

    def A_phi(self, r, z, scale: int = 1):
        """The dipole's A_φ (T m), exact outside (``scale`` accepted for the common interface)."""
        r = np.asarray(r, float)
        z = np.asarray(z, float)
        self._outside(r, z)
        return MU0 * self.moment * r / (4 * math.pi * (r * r + z * z) ** 1.5)

    def B_r(self, r, z):
        r = np.asarray(r, float)
        z = np.asarray(z, float)
        self._outside(r, z)
        return 3 * MU0 * self.moment * r * z / (4 * math.pi * (r * r + z * z) ** 2.5)

    def B_rz(self, r, z):
        """(B_r, B_z) in T at (r, z): outside the dipole's, inside the uniform 2µ₀M/3 along +z."""
        r, z = np.broadcast_arrays(np.asarray(r, float), np.asarray(z, float))
        s2 = r * r + z * z
        inside = s2 < self.R ** 2
        q = MU0 * self.moment / (4 * math.pi) / np.where(inside, 1.0, s2) ** 2.5
        return np.where(inside, 0.0, 3 * q * r * z), np.where(inside, 2 * self.Br / 3, q * (2 * z * z - r * r))

    def mass(self, density: float) -> float:
        return _pos(T("the density"), density) * self.volume


def _cross(a, b):
    """a × b over the last axis (as numpy.cross, without its overhead for a few points)."""
    return np.stack([a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1], a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2],
                     a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]], -1)


def _segment_A(P1, P2, X, I):
    """A (T m) at X (…, 3) of a straight current I from P1 to P2 (closed form): µ₀I/(4π) û 2 artanh(ℓ/(r₁ + r₂))
    = µ₀I/(4π) û ln((r₁ + r₂ + ℓ)/(r₁ + r₂ − ℓ)), r_k = |X − P_k|, û the segment's direction."""
    d = P2 - P1
    ell = float(np.linalg.norm(d))
    r1 = np.linalg.norm(X - P1, axis=-1)
    r2 = np.linalg.norm(X - P2, axis=-1)
    return (MU0 * I / (4 * math.pi) * 2.0 * np.arctanh(ell / (r1 + r2)))[..., None] * (d / ell)


class DiametricCylinder:
    """A cylinder magnetised across its axis (diametrically; the magnet a generator spins about its own axis): radius
    a, length h, remanence B_r (µ₀M, T); in its own frame the geometric axis is z and M lies along +x (the north pole
    on the +x side). Its bound current is K = M × n̂ on the whole surface: M sin φ along the axis on the side (n̂ =
    (cos φ, sin φ, 0)) and ∓M ŷ on the end faces z = ±h/2 (M is tangential to the faces, so M × n̂ is not zero there:
    the faces carry the side's current across, a closed distribution of divergence zero). Grouped by x = a cos φ, the
    two side lines at ±a sin φ and the two faces' strips at that x form one plane rectangle (height h, width 2a sin φ,
    current M a sin φ dφ, φ ∈ (0, π), its moment along +x; the rectangles' moments add up to M·πa²h): the vector
    potential of each rectangle's four straight sides in closed form (``_segment_A``), integrated over φ by
    Gauss–Legendre panels no longer in arc a·Δφ than twice the nearest field point's distance from the magnet (refused
    on the magnet or inside it, and closer than πa/800). ``A_local`` in its own frame; posed by ``flux_linkage(…,
    axis=the magnetisation's direction, body_axis=the geometric axis)``. The same idealisations as ``Cylinder``."""

    diametric = True

    def __init__(self, radius: float, length: float, Br: float):
        self.a = _pos(T("the magnet's radius"), radius)
        self.h = _pos(T("the magnet's length"), length)
        if not (math.isfinite(Br) and Br != 0.0):
            raise _bad(T("induction: the remanence must be finite and non-zero"))
        self.b = 0.0
        self.Br = float(Br)
        self.K = self.Br / MU0                   # M (A/m): the side's current density at φ = 90°
        self.volume = math.pi * self.a ** 2 * self.h
        self.moment = self.K * self.volume       # along the magnet's own +x

    def _panels(self, p, scale=1):
        rho = np.hypot(p[..., 0], p[..., 1])
        d = np.hypot(np.maximum(0.0, rho - self.a), np.maximum(0.0, np.abs(p[..., 2]) - self.h / 2))
        dmin = float(np.min(d)) if d.size else self.a
        if not dmin > 1e-9 * self.a:
            raise coded(ValueError(T("induction: a field point lies on or inside a diametric magnet")),
                        "induction.inside_source")
        need = math.ceil(math.pi * self.a / (2.0 * dmin))
        if need > _MAX_PANELS:
            raise coded(ValueError(T("induction: a field point lies closer than {d} m to a magnet's surface current, "
                                     "where its quadrature does not reach the stated accuracy",
                                     d=math.pi * self.a / 800)), "induction.inside_source")
        return int(max(1, need)) * int(scale)

    def A_local(self, p, scale: int = 1):
        """A (T m, the magnet's frame) at the points p (…, 3) of that frame."""
        p = np.asarray(p, float)
        P = self._panels(p, scale)
        x, w = _GL16
        hz = 0.5 * self.h
        out = np.zeros(p.shape)
        edges = np.linspace(0.0, math.pi, P + 1)
        for f0, f1 in zip(edges[:-1], edges[1:]):
            for fj, wj in zip(0.5 * (f0 + f1) + 0.5 * (f1 - f0) * x, 0.5 * (f1 - f0) * w):
                xc, ys = self.a * math.cos(fj), self.a * math.sin(fj)
                I = self.K * self.a * math.sin(fj) * wj
                c = [np.array([xc, ys, -hz]), np.array([xc, ys, hz]), np.array([xc, -ys, hz]),
                     np.array([xc, -ys, -hz])]          # up at +y, across the top to −y, down, back at the bottom
                for k in range(4):
                    out = out + _segment_A(c[k], c[(k + 1) % 4], p, I)
        return out

    def B_local(self, p):
        """B (T, the magnet's frame) at the points p (…, 3) of that frame, inside too, in closed form. With ψ(r, z) the
        Newtonian potential of the solid cylinder (∇²ψ = −1 inside) a magnetisation M x̂ gives H = M ∇(cos φ ∂ψ/∂r), and
        the same cylinder magnetised along its axis has A_φ/µ₀M = −∂ψ/∂r, B_r/µ₀M = ∂²ψ/∂r∂z, B_z/µ₀M = −∂²ψ/∂r² −
        (1/r)∂ψ/∂r: so with these three (``_sheet``)

            B/µ₀M = cos φ (A_φ/r − B_z) r̂ + sin φ (A_φ/r) φ̂ + cos φ B_r ẑ   (+ x̂ inside).

        On the surface the mean of its two sides (B's tangential part jumps there by µ₀M × n̂)."""
        p = np.asarray(p, float)
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        r = np.hypot(x, y)
        br, bz, ar = _sheet(self.a, self.h, r, z, potential=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            c, s = np.where(r > 0, x / r, 1.0), np.where(r > 0, y / r, 0.0)
        hr, hf = c * (ar - bz), s * ar
        e = np.maximum(r - self.a, np.abs(z) - 0.5 * self.h)
        jump = np.where(e < 0, 1.0, np.where(e == 0, 0.5, 0.0))
        return self.Br * np.stack([c * hr - s * hf + jump, s * hr + c * hf, c * br], -1)

    def mass(self, density: float) -> float:
        return _pos(T("the density"), density) * self.volume


def _axisymmetric(source, what):
    if getattr(source, "diametric", False):
        raise _bad(T("induction: {what} needs an axially magnetised (axisymmetric) source", what=what))


def _basis(axis):
    """An orthonormal frame (e1, e2, e3) with e3 along ``axis``."""
    e3 = np.asarray(axis, float)
    n = float(np.linalg.norm(e3))
    if not (math.isfinite(n) and n > 0):
        raise _bad(T("induction: a magnet's axis must be a non-zero vector"))
    e3 = e3 / n
    ref = np.array([1.0, 0.0, 0.0]) if abs(e3[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    if abs(e3[1]) < 1e-15 and abs(e3[0]) < 0.9:            # an axis in the x–z plane: e2 = ŷ exactly
        e2 = np.array([0.0, 1.0, 0.0])
        e1 = np.cross(e2, e3)
    else:
        e1 = ref - (ref @ e3) * e3
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(e3, e1)
    return e1, e2, e3


def _diametric_frame(axis, body_axis):
    """The frame (e1, e2, e3) of a diametric magnet: e1 its magnetisation (``axis``), e3 its geometric axis
    (``body_axis``, normal to it), e2 = e3 × e1."""
    if body_axis is None:
        raise _bad(T("induction: a diametrically magnetised magnet needs its geometric axis (body_axis)"))
    e1 = np.asarray(axis, float)
    e3 = np.asarray(body_axis, float)
    n1, n3 = float(np.linalg.norm(e1)), float(np.linalg.norm(e3))
    if not (math.isfinite(n1) and n1 > 0 and math.isfinite(n3) and n3 > 0):
        raise _bad(T("induction: a magnet's axis must be a non-zero vector"))
    e1, e3 = e1 / n1, e3 / n3
    if abs(float(e1 @ e3)) > 1e-9:
        raise _bad(T("induction: a diametric magnet's magnetisation must be normal to its geometric axis"))
    e1 = e1 - (e1 @ e3) * e3
    e1 /= np.linalg.norm(e1)
    return e1, np.cross(e3, e1), e3


def _check_body_axis(source, axis, body_axis):
    """An axially magnetised source takes no separate geometric axis (or one along its magnetisation)."""
    if body_axis is None or getattr(source, "diametric", False):
        return
    a = np.asarray(axis, float)
    b = np.asarray(body_axis, float)
    if not float(np.linalg.norm(np.cross(a, b))) <= 1e-12 * float(np.linalg.norm(a) * np.linalg.norm(b)):
        raise _bad(T("induction: an axially magnetised magnet's geometric axis is its magnetisation's"))


def vector_potential(source, points, centre=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0), scale: int = 1,
                     body_axis=None):
    """A (T m, lab frame) of ``source`` posed with its centre at ``centre`` and its magnetisation along ``axis`` (a
    ``DiametricCylinder`` also with its geometric axis ``body_axis``, normal to ``axis``), at ``points`` (…, 3);
    ``scale`` multiplies the source's quadrature."""
    p = np.asarray(points, float) - np.asarray(centre, float)
    if getattr(source, "diametric", False):
        e1, e2, e3 = _diametric_frame(axis, body_axis)
        loc = np.stack([p @ e1, p @ e2, p @ e3], -1)
        al = source.A_local(loc, scale)
        return al[..., 0:1] * e1 + al[..., 1:2] * e2 + al[..., 2:3] * e3
    _check_body_axis(source, axis, body_axis)
    e1, e2, e3 = _basis(axis)
    x, y, z = p @ e1, p @ e2, p @ e3
    r = np.hypot(x, y)
    a = source.A_phi(r, z, scale)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(r > 0, a / np.where(r > 0, r, 1.0), 0.0)
    return (-y * s)[..., None] * e1 + (x * s)[..., None] * e2


# ======================================================================================================================
# turns and windings
# ======================================================================================================================

def _gl(n):
    return np.polynomial.legendre.leggauss(int(n))


def _octant(p, c, n):
    """The turn's piece from the polar angle 45° to 90° (counter-clockwise): the corner arc of radius c about (p, p)
    from 45° to 90°, then the straight side y = p + c from x = p to 0. Points (M, 2) and dl (M, 2)."""
    x, w = _gl(n)
    pts, dls = [], []
    if c > 0:
        al = math.pi / 8 * 3 + math.pi / 8 * x                 # 45° … 90°
        pts.append(np.stack([p + c * np.cos(al), p + c * np.sin(al)], -1))
        dls.append(np.stack([-c * np.sin(al), c * np.cos(al)], -1) * (math.pi / 8 * w)[:, None])
    if p > 0:
        xs = 0.5 * p * (1 - x)                                  # p … 0
        pts.append(np.stack([xs, np.full_like(xs, p + c)], -1))
        dls.append(np.stack([-0.5 * p * w, np.zeros_like(w)], -1))
    return np.concatenate(pts), np.concatenate(dls)


def turn_path(p, c, n=12):
    """A whole turn (counter-clockwise about +z): the octant mirrored in the diagonal and turned by 90° steps.
    Points (M, 2), dl (M, 2)."""
    P, D = _octant(p, c, n)
    # the mirror of the octant in the line x = y runs 0° … 45° backwards: reverse it to keep the sense
    Pm, Dm = P[::-1, ::-1], -D[::-1, ::-1]
    P8, D8 = np.concatenate([Pm, P]), np.concatenate([Dm, D])     # 0° … 90°
    out_p, out_d = [], []
    for k in range(4):
        cth, sth = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        Rm = np.array([[cth, -sth], [sth, cth]])
        out_p.append(P8 @ Rm.T)
        out_d.append(D8 @ Rm.T)
    return np.concatenate(out_p), np.concatenate(out_d)


@dataclass
class Winding:
    """N turns uniformly over a section: ``shape`` "circle" (radii r0 … r0 + t), "square" (sharp corners, half-sides
    p … p + t) or "wound" (a square former of half-side p, the turn at offset d ∈ [0, t] with straight sides at p + d
    and corners of radius d), axially over [centre − ℓ/2, centre + ℓ/2] along the coil's axis (+z); ``thickness`` or
    ``length`` 0 for a single layer or a single plane."""
    shape: str
    inner: float
    thickness: float
    length: float
    turns: float
    centre: float = 0.0
    n_t: int = 6
    n_z: int = 12
    n_path: int = 12

    def __post_init__(self):
        if self.shape not in ("circle", "square", "wound"):
            raise _bad(T("induction: a winding's shape is circle, square or wound"))
        _pos(T("the winding's inner size"), self.inner)
        _pos(T("the winding's thickness"), self.thickness, zero=True)
        _pos(T("the winding's length"), self.length, zero=True)
        _pos(T("the number of turns"), self.turns)

    def turn_list(self, scale: int = 1):
        """[(p, c, z, weight)], the weights summing to 1."""
        nt = 1 if self.thickness == 0 else self.n_t * scale
        nz = 1 if self.length == 0 else self.n_z * scale
        xt, wt = _gl(nt) if nt > 1 else (np.zeros(1), np.full(1, 2.0))
        xz, wz = _gl(nz) if nz > 1 else (np.zeros(1), np.full(1, 2.0))
        out = []
        for a, wa in zip(0.5 * self.thickness * (xt + 1), 0.5 * wt):
            if self.shape == "circle":
                p, c = 0.0, self.inner + a
            elif self.shape == "square":
                p, c = self.inner + a, 0.0
            else:
                p, c = self.inner, a
            for zz, wb in zip(self.centre + 0.5 * self.length * xz, 0.5 * wz):
                out.append((p, c, zz, wa * wb))
        return out

    def path_points(self, scale: int = 1, octant: bool = False):
        """All turns' points (T, M, 3), dl (T, M, 3) and weights (T,); ``octant``: only the 45°–90° piece (×8 by the
        square's symmetry, for an axisymmetric field)."""
        P, D, W = [], [], []
        for p, c, zz, w in self.turn_list(scale):
            pts, dl = (_octant(p, c, self.n_path * scale) if octant else turn_path(p, c, self.n_path * scale))
            P.append(np.column_stack([pts, np.full(len(pts), zz)]))
            D.append(np.column_stack([dl, np.zeros(len(dl))]))
            W.append(w)
        return np.array(P), np.array(D), np.array(W)


def _axial(centre, axis):
    c = np.asarray(centre, float)
    a = np.asarray(axis, float)
    return abs(c[0]) == 0 and abs(c[1]) == 0 and a[0] == 0 and a[1] == 0


def flux_linkage(source, winding: Winding, centre=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0), scale: int = 1,
                 octant: bool = True, body_axis=None) -> float:
    """Ψ (Wb-turns) of ``winding`` (axis +z) due to ``source`` with its centre at ``centre`` and its magnetisation
    along ``axis`` (a ``DiametricCylinder`` also with its geometric axis ``body_axis``): N × the weighted mean of ∮A·dl
    over the turns. ``scale`` multiplies every quadrature order: the winding's (thickness, length, path) and the
    source's own (a magnet's panels). For an axisymmetric source on the axis, aligned with it, one eighth of each turn
    × 8 (the square's symmetry; ``octant=False``: the whole turn)."""
    if octant and _axial(centre, axis) and not getattr(source, "diametric", False):
        _check_body_axis(source, axis, body_axis)
        P, D, W = winding.path_points(scale, octant=True)
        r = np.hypot(P[..., 0], P[..., 1])
        sgn = 1.0 if float(axis[2]) > 0 else -1.0
        a = source.A_phi(r, sgn * (P[..., 2] - float(centre[2])), scale) * sgn
        # A_φ φ̂·dl, φ̂ = (−y, x)/r
        dot = a * (-P[..., 1] * D[..., 0] + P[..., 0] * D[..., 1]) / r
        return float(winding.turns * 8.0 * np.sum(W * dot.sum(-1)))
    P, D, W = winding.path_points(scale)
    A = vector_potential(source, P, centre, axis, scale, body_axis)
    return float(winding.turns * np.sum(W * np.einsum("tmk,tmk->t", A, D)))


def dlinkage_dz(source, winding: Winding, z_m: float, scale: int = 1, sign: float = 1.0) -> float:
    """dΨ/dz_m (Wb-turns/m) for a magnet on the coil's axis at z_m, its axis along +z (``sign`` −1: along −z), moved
    along the axis: ∮ B_r φ̂·dl with the exact B_r (no differencing)."""
    _axisymmetric(source, "dlinkage_dz")
    P, D, W = winding.path_points(scale, octant=True)
    r = np.hypot(P[..., 0], P[..., 1])
    b = source.B_r(r, sign * (P[..., 2] - z_m))
    dot = b * (-P[..., 1] * D[..., 0] + P[..., 0] * D[..., 1]) / r
    return float(winding.turns * 8.0 * np.sum(W * dot.sum(-1)))


def segment_B(P1, P2, X):
    """B (T per ampere) of a straight current from P1 to P2 at X (..., 3), all broadcast: µ₀/(4π) (r₁ × r₂)(|r₁| + |r₂|)
    / (|r₁||r₂|(|r₁||r₂| + r₁·r₂)), r_k = X − P_k (Biot–Savart integrated along the segment). The sum in the denominator
    cancels beside the wire (its value there is ρ²ℓ²/2|r₁||r₂|) and the cross product far from a short segment: where
    either loses more than two digits it is replaced by a form that does not, |r₁||r₂| + r₁·r₂ = ρ² + ρ²(s₁² + s₂² +
    ρ²)/(|r₁||r₂| + |s₁s₂|) (s_k = r_k·û, ρ = |û × r₁|, s₁s₂ < 0) and r₁ × r₂ = (P2 − P1) × r₁. On the segment itself
    the result is not finite; on its line beyond the ends it is 0."""
    r1 = X - P1
    r2 = X - P2
    n1 = np.asarray(np.linalg.norm(r1, axis=-1))
    n2 = np.asarray(np.linalg.norm(r2, axis=-1))
    cr = _cross(r1, r2)
    nn = np.asarray(n1 * n2)
    sm = np.asarray(nn + np.einsum("...k,...k->...", r1, r2))
    d = np.broadcast_to(np.asarray(P2, float) - np.asarray(P1, float), cr.shape)
    ell = np.asarray(np.linalg.norm(d, axis=-1))
    beside = np.asarray(sm < 0.01 * nn)
    away = np.asarray(n1 + n2 > 100.0 * ell)
    if away.any():
        cr[away] = _cross(d[away], np.broadcast_to(r1, cr.shape)[away])
    with np.errstate(divide="ignore", invalid="ignore"):
        if beside.any():
            u = d[beside] / ell[beside][..., None]
            p, q = np.broadcast_to(r1, cr.shape)[beside], np.broadcast_to(r2, cr.shape)[beside]
            s1, s2 = np.sum(u * p, -1), np.sum(u * q, -1)
            rho2 = np.sum(_cross(u, p) ** 2, -1)
            sm[beside] = rho2 * (1.0 + (s1 * s1 + s2 * s2 + rho2) / (nn[beside] + np.abs(s1 * s2)))
        return MU0 / (4 * math.pi) * cr * ((n1 + n2) / (nn * sm))[..., None]


_segment_B = segment_B          # its name before 2026-12-26


def reciprocal_linkage(magnet, winding: Winding, centre=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0),
                       n_r: int = 10, n_phi: int = 24, n_z: int = 16, body_axis=None) -> float:
    """The second method: Ψ = ∫_magnet M·B_c dV / I_c (reciprocity of the mutual inductance), B_c of the winding's
    square turns with sharp corners by Biot–Savart (straight segments, closed form), the magnet's volume by
    Gauss–Legendre in r and z and the trapezoid rule in φ. Square windings only; a ``Cylinder`` (M along ``axis``) or
    a ``DiametricCylinder`` (M along ``axis``, the volume about ``body_axis``)."""
    if winding.shape != "square":
        raise _bad(T("induction: the reciprocity method is for windings of square turns"))
    if getattr(magnet, "diametric", False):
        e1, e2, e3 = _diametric_frame(axis, body_axis)
        mdir = e1
    else:
        _check_body_axis(magnet, axis, body_axis)
        e1, e2, e3 = _basis(axis)
        mdir = e3
    xr, wr = _gl(n_r)
    rr = magnet.b + 0.5 * (magnet.a - magnet.b) * (xr + 1)
    wr = 0.5 * (magnet.a - magnet.b) * wr * rr
    ph = 2 * math.pi * np.arange(n_phi) / n_phi
    wp = np.full(n_phi, 2 * math.pi / n_phi)
    xz, wz = _gl(n_z)
    zz = 0.5 * magnet.h * xz
    wz = 0.5 * magnet.h * wz
    R_, PH, Z = np.meshgrid(rr, ph, zz, indexing="ij")
    Wt = (wr[:, None, None] * wp[None, :, None] * wz[None, None, :]).ravel()
    loc = np.stack([R_ * np.cos(PH), R_ * np.sin(PH), Z], -1).reshape(-1, 3)
    X = np.asarray(centre, float) + loc[:, :1] * e1 + loc[:, 1:2] * e2 + loc[:, 2:3] * e3
    Bdot = np.zeros(len(X))
    for p, c, zt, w in winding.turn_list():
        corners = [(p, p), (-p, p), (-p, -p), (p, -p)]          # counter-clockwise
        Bt = np.zeros_like(X)
        for k in range(4):
            a1 = np.array([*corners[k], zt])
            a2 = np.array([*corners[(k + 1) % 4], zt])
            Bt += _segment_B(a1, a2, X)
        Bdot += w * (Bt @ mdir)
    return float(winding.turns * magnet.K * np.sum(Wt * Bdot))


# ======================================================================================================================
# linkage tables
# ======================================================================================================================

@dataclass
class LinkageTable:
    """Ψ(s) on a grid: kind "z" (a magnet moved along the coil's axis; cubic Hermite through Ψ and the exact Ψ') or
    "theta" (a magnet turned about a line normal to the axis; periodic, trigonometric). ``error``: the measured
    errors (Wb-turns and Wb-turns per unit of s): quadrature (doubled orders) and interpolation (midpoints)."""
    kind: str
    s: np.ndarray
    psi: np.ndarray
    dpsi: np.ndarray
    error: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    def __post_init__(self):
        self.s = np.asarray(self.s, float)
        self.psi = np.asarray(self.psi, float)
        self.dpsi = np.asarray(self.dpsi, float)
        if self.kind == "theta":
            n = self.psi.size
            self._c = np.fft.rfft(self.psi) / n
            self._k = np.arange(self._c.size)
            if n % 2 == 0:                    # the Nyquist term split evenly (a real, symmetric interpolant)
                self._c[-1] *= 0.5
        elif self.kind != "z":
            raise _bad(T("induction: a linkage table's kind is z or theta"))

    @property
    def range(self):
        return (float(self.s[0]), float(self.s[-1])) if self.kind == "z" else (-math.inf, math.inf)

    def __call__(self, s, der: int = 0):
        """Ψ (der 0), dΨ/ds (1) or d²Ψ/ds² (2) at s (refused outside a "z" table's range)."""
        s = np.asarray(s, float)
        if self.kind == "theta":
            c = self._c * (1j * self._k) ** der * np.where(self._k == 0, 1.0, 2.0)
            return np.real(np.exp(1j * np.multiply.outer(s, self._k)) @ c)
        lo, hi = self.range
        if np.any((s < lo) | (s > hi)):
            raise coded(ValueError(T("induction: the position {s} m lies outside the linkage table's range "
                                     "[{lo}, {hi}] m", s=float(np.max(np.abs(s))), lo=lo, hi=hi)),
                        "induction.out_of_table")
        j = np.clip(np.searchsorted(self.s, s, side="right") - 1, 0, self.s.size - 2)
        h = self.s[j + 1] - self.s[j]
        u = (s - self.s[j]) / h
        p0, p1, d0, d1 = self.psi[j], self.psi[j + 1], self.dpsi[j] * h, self.dpsi[j + 1] * h
        if der == 0:
            return ((2 * u ** 3 - 3 * u ** 2 + 1) * p0 + (u ** 3 - 2 * u ** 2 + u) * d0
                    + (-2 * u ** 3 + 3 * u ** 2) * p1 + (u ** 3 - u ** 2) * d1)
        if der == 1:
            return ((6 * u ** 2 - 6 * u) * p0 + (3 * u ** 2 - 4 * u + 1) * d0 + (-6 * u ** 2 + 6 * u) * p1
                    + (3 * u ** 2 - 2 * u) * d1) / h
        return ((12 * u - 6) * p0 + (6 * u - 4) * d0 + (-12 * u + 6) * p1 + (6 * u - 2) * d1) / (h * h)


def axial_table(source, winding: Winding, z, sign: float = 1.0, check_every: int = 10) -> LinkageTable:
    """Ψ(z) and dΨ/dz of ``winding`` for ``source`` on the axis at each z of the grid (its axis along +z, ``sign``
    −1: along −z), with the measured errors: «quadrature» the largest change of Ψ and of Ψ' at every
    ``check_every``-th node when all orders are doubled, «interpolation» the largest difference between the Hermite
    interpolant and direct values at the midpoints of the grid (Ψ and Ψ')."""
    _axisymmetric(source, "axial_table")
    z = np.asarray(z, float)
    if z.ndim != 1 or z.size < 2 or np.any(np.diff(z) <= 0):
        raise _bad(T("induction: a table's grid must be increasing"))
    ax = (0.0, 0.0, float(sign))
    psi = np.array([flux_linkage(source, winding, (0, 0, zz), ax) for zz in z])
    dpsi = np.array([dlinkage_dz(source, winding, zz, sign=sign) for zz in z])
    tab = LinkageTable("z", z, psi, dpsi, meta={"winding": winding, "sign": sign})
    idx = range(0, z.size, max(1, int(check_every)))
    qp = max(abs(flux_linkage(source, winding, (0, 0, z[i]), ax, scale=2) - psi[i]) for i in idx)
    qd = max(abs(dlinkage_dz(source, winding, z[i], scale=2, sign=sign) - dpsi[i]) for i in idx)
    zm = 0.5 * (z[1:] + z[:-1])
    pm = np.array([flux_linkage(source, winding, (0, 0, zz), ax) for zz in zm])
    dm = np.array([dlinkage_dz(source, winding, zz, sign=sign) for zz in zm])
    tab.error = {"quadrature_psi": float(qp), "quadrature_dpsi": float(qd),
                 "interpolation_psi": float(np.max(np.abs(tab(zm) - pm))),
                 "interpolation_dpsi": float(np.max(np.abs(tab(zm, 1) - dm))),
                 "psi_scale": float(np.max(np.abs(psi))), "dpsi_scale": float(np.max(np.abs(dpsi)))}
    return tab


def rotation_table(source, winding: Winding, centre_z: float, n: int = 32, about=(0.0, 1.0, 0.0)) -> LinkageTable:
    """Ψ(θ) of ``winding`` for ``source`` centred on the coil's axis at ``centre_z``, its magnetisation turned by θ
    from +z about the line ``about`` through its centre (normal to the coil's axis; default y: the magnetisation
    cos θ ẑ + sin θ (about × ẑ) = (sin θ, 0, cos θ)), at n equally spaced θ; Ψ'(θ) from the trigonometric
    interpolant. Two benches: a ``Cylinder`` (axially magnetised) **tumbles** about a diameter (its geometric axis turns
    with its magnetisation); a ``DiametricCylinder`` **spins about its own axis**, which is ``about`` (only its
    magnetisation turns: Ψ(θ) = Ψ(0) cos θ exactly when ``about`` is a symmetry line of the turns, a side's or a
    diagonal's direction of a square). A magnet centred on its line of rotation has Ψ(θ + π) = −Ψ(θ): no even
    harmonics; for n ≡ 2 (mod 4) the Nyquist harmonic n/2 is odd and is kept (split evenly between ±n/2: the
    interpolant passes through the nodes). Errors: «interpolation» the largest difference from direct values at the
    midpoints, «quadrature» at four angles with doubled orders (the winding's and the magnet's)."""
    n = int(n)
    if n < 4:
        raise _bad(T("induction: a rotation table needs at least four angles"))
    ab = np.asarray(about, float)
    nab = float(np.linalg.norm(ab))
    if not (math.isfinite(nab) and nab > 0 and abs(ab[2]) <= 1e-12 * nab):
        raise _bad(T("induction: a rotation table's axis of rotation must be a non-zero vector normal to the coil's "
                     "axis"))
    ab = ab / nab
    side = np.cross(ab, (0.0, 0.0, 1.0))
    th = 2 * math.pi * np.arange(n) / n
    c = (0.0, 0.0, float(centre_z))
    ax = lambda t: (math.sin(t) * float(side[0]), math.sin(t) * float(side[1]), math.cos(t))
    body = tuple(ab) if getattr(source, "diametric", False) else None
    psi = np.array([flux_linkage(source, winding, c, ax(t), body_axis=body) for t in th])
    tab = LinkageTable("theta", th, psi, np.zeros(n), meta={"winding": winding, "centre_z": centre_z,
                                                             "about": tuple(ab)})
    tab.dpsi = tab(th, 1)
    mid = th + math.pi / n
    pm = np.array([flux_linkage(source, winding, c, ax(t), body_axis=body) for t in mid])
    sel = th[:: max(1, n // 4)]
    q = max(abs(flux_linkage(source, winding, c, ax(t), scale=2, body_axis=body)
                - flux_linkage(source, winding, c, ax(t), body_axis=body)) for t in sel)
    tab.error = {"interpolation_psi": float(np.max(np.abs(tab(mid) - pm))), "quadrature_psi": float(q),
                 "psi_scale": float(np.max(np.abs(psi)))}
    return tab


# ======================================================================================================================
# motion: the body, the coil's current and the wall's drag in one ODE
# ======================================================================================================================

def move(mass: float, s0: float, v0: float, t_end: float, *, table: LinkageTable | None = None, R: float = math.inf,
         L: float = 0.0, i0: float = 0.0, g: float = 0.0, drag=None, force=None, t_eval=None, rtol: float = 1e-10,
         atol: float = 1e-14, max_step: float = math.inf, stop=None) -> dict:
    """The body (``mass`` kg, or a moment of inertia kg m² for θ) along its coordinate s from (s0, v0), the coil of
    ``table`` (beyond a "z" table's ends Ψ is held: Ψ' = 0) closed through the series resistance ``R`` (Ω; inf: open,
    no current) and inductance ``L`` (H; 0: the
    current follows at once, i = −Ψ'v/R), the acceleration ``g`` along +s (−9.81 for a fall with s upward), the wall's
    drag coefficient ``drag`` (a number or a callable K(s), N s/m), an external force ``force(t, s, v)``. DOP853 to
    ``t_end`` (or to ``stop``'s event: a callable(t, s, v) whose crossing of zero ends the run). Returns arrays t, s,
    v, i, emf (−Ψ'v: the EMF in the turns' positive sense), F_coil (iΨ'), F_wall (−Kv) and the ledger: kinetic,
    potential, magnetic (½Li²), heat_coil, heat_wall, work_ext, and «residual» = the change of their sum (minus the
    external work), with «scale» the largest of its terms."""
    from scipy.integrate import solve_ivp
    m = _pos(T("the mass"), mass)
    R = float(R)
    if not (R > 0):
        raise _bad(T("induction: the loop's resistance must be > 0 (inf: open)"))
    L = _pos(T("the inductance"), L, zero=True)
    open_ = math.isinf(R) or table is None
    K = (lambda s: 0.0) if drag is None else (drag if callable(drag) else (lambda s, k=float(drag): k))
    Fx = (lambda t, s, v: 0.0) if force is None else force
    if table is None:
        dps = lambda s: 0.0
    else:                      # beyond a "z" table's ends the flux is held (Ψ' = 0: the magnet far away)
        lo_, hi_ = table.range
        dps = lambda s: float(table(s, 1)) if lo_ <= s <= hi_ else 0.0
    states_i = (not open_) and L > 0

    def rhs(t, y):
        s, v = y[0], y[1]
        d = dps(s)
        if open_:
            i = 0.0
        elif states_i:
            i = y[2]
        else:
            i = -d * v / R
        k = K(s)
        fe = Fx(t, s, v)
        out = [v, (i * d - k * v + fe) / m + g]
        if states_i:
            out.append((-d * v - R * i) / L)
        out += [0.0 if open_ else R * i * i, k * v * v, fe * v, -d * v]
        return out

    y0 = [s0, v0] + ([i0] if states_i else []) + [0.0, 0.0, 0.0, 0.0]
    ev = None
    if stop is not None:
        ev = lambda t, y: stop(t, y[0], y[1])
        ev.terminal = True
    sol = solve_ivp(rhs, (0.0, t_end), y0, method="DOP853", rtol=rtol, atol=atol, t_eval=t_eval, events=ev,
                    max_step=max_step, dense_output=False)
    if not sol.success:
        raise coded(RuntimeError(T("induction: the motion's integration failed ({msg})", msg=str(sol.message))),
                    "induction.bad_input")
    t = sol.t
    s, v = sol.y[0], sol.y[1]
    k0 = 3 if states_i else 2
    d = np.array([dps(x) for x in s])
    if open_:
        i = np.zeros_like(s)
    elif states_i:
        i = sol.y[2]
    else:
        i = -d * v / R
    kin = 0.5 * m * v * v
    pot = -m * g * s
    mag = 0.5 * L * i * i
    hc, hw, we, emf_int = sol.y[k0], sol.y[k0 + 1], sol.y[k0 + 2], sol.y[k0 + 3]
    total = kin + pot + mag + hc + hw - we
    resid = total - total[0]
    scale = max(float(np.max(np.abs(a))) for a in (kin - kin[0], pot - pot[0], mag, hc, hw, we)) or 1.0
    return {"t": t, "s": s, "v": v, "i": i, "emf": -d * v, "emf_integral": emf_int, "F_coil": i * d,
            "F_wall": -np.array([K(x) for x in s]) * v, "kinetic": kin, "potential": pot, "magnetic": mag,
            "heat_coil": hc, "heat_wall": hw, "work_ext": we, "residual": resid, "scale": scale,
            "events": sol.t_events}


# ======================================================================================================================
# eddy currents in an axisymmetric wall
# ======================================================================================================================

def magnetic_reynolds(sigma: float, v: float, w: float) -> float:
    """µ₀σ|v|w: the wall's eddy currents' own field relative to the magnet's (the quasi-static, no-reaction model of
    ``wall_drag`` needs it ≪ 1)."""
    v = float(v)
    if not math.isfinite(v):
        raise _bad(T("induction: {name} = {value} must be finite and {rule}", name=T("the speed"), value=v,
                     rule="finite"))
    return MU0 * _pos(T("the conductivity"), sigma) * abs(v) * _pos(T("the wall's thickness"), w)


def wall_drag(source, r_in: float, r_out: float, sigma: float, z_lo: float = -math.inf, z_hi: float = math.inf,
              z_m: float = 0.0, epsrel: float = 1e-10) -> float:
    """K (N s/m) of a conducting wall r_in ≤ r ≤ r_out, z_lo ≤ z ≤ z_hi (coaxial with the source, which is at z_m with
    its axis along the wall's): K = σ ∫∫ 2πr B_r(r, z − z_m)² dr dz by adaptive quadrature (the radial field exact)."""
    from scipy.integrate import quad
    _axisymmetric(source, "wall_drag")
    r_in = _pos(T("the wall's inner radius"), r_in)
    if not r_out > r_in:
        raise _bad(T("induction: a wall's outer radius must exceed its inner radius"))
    sigma = _pos(T("the conductivity"), sigma)
    rmax = getattr(source, "a", getattr(source, "R", 0.0))       # the source's radius: the quadrature's scale
    if isinstance(source, Cylinder) and r_in <= source.a:
        raise coded(ValueError(T("induction: the wall must lie outside the magnet")), "induction.inside_source")
    h2 = getattr(source, "h", 0.0) / 2
    lo, hi = z_lo - z_m, z_hi - z_m
    span = max(h2, r_out, rmax)
    cuts = sorted({c for c in (-h2 - span, -h2, 0.0, h2, h2 + span) if lo < c < hi} | {lo, hi})

    def inner(r):
        f = lambda z: float(source.B_r(r, z)) ** 2
        return sum(quad(f, a, b, epsabs=0.0, epsrel=epsrel, limit=400)[0] for a, b in zip(cuts[:-1], cuts[1:]))
    val = quad(lambda r: 2 * math.pi * r * inner(r), r_in, r_out, epsabs=0.0, epsrel=epsrel, limit=200)[0]
    return sigma * val


def dipole_wall_drag(m: float, r_in: float, r_out: float | None = None, sigma: float = 1.0, w: float | None = None):
    """The dipole's closed forms: an infinite wall r_in … r_out, K = 45µ₀²m²σ(r_in⁻³ − r_out⁻³)/3072; with ``w`` (and
    r_in the mean radius a) the thin wall 45µ₀²m²σw/(1024a⁴)."""
    m = float(m)
    if not (math.isfinite(m) and m != 0.0):
        raise _bad(T("induction: a dipole's moment must be finite and non-zero"))
    sigma = _pos(T("the conductivity"), sigma)
    r_in = _pos(T("the wall's inner radius"), r_in)
    if w is not None:
        return 45 * MU0 ** 2 * m * m * sigma * _pos(T("the wall's thickness"), w) / (1024 * r_in ** 4)
    if r_out is None or not float(r_out) > r_in:
        raise _bad(T("induction: a wall's outer radius must exceed its inner radius"))
    return 45 * MU0 ** 2 * m * m * sigma * (r_in ** -3 - float(r_out) ** -3) / 3072


# ======================================================================================================================
# a ring
# ======================================================================================================================

def ring_resistance(radius: float, area: float, sigma: float) -> float:
    """R = 2πa/(σA) (Ω): the DC resistance round a ring of mean radius a and section A (first order in the section:
    the current's longer path outside, shorter inside, cancel to that order)."""
    a = _pos(T("the ring's radius"), radius)
    return 2 * math.pi * a / (_pos(T("the section"), area) * _pos(T("the conductivity"), sigma))


def gmd_circle(b: float) -> float:
    """The geometric mean distance of a disc of radius b from itself: b e^{−1/4}."""
    return _pos(T("the section's radius"), b) * math.exp(-0.25)


def gmd_rectangle(w: float, h: float) -> float:
    """The geometric mean distance of a w × h rectangle from itself (Maxwell's closed form, as restated by Rosa, Bull.
    Bur. Stand. 4, 301 (1908); checked numerically in the tests): ln g = ln √(w² + h²) − (w²/6h²) ln √(1 + h²/w²) −
    (h²/6w²) ln √(1 + w²/h²) + (2w/3h) arctan(h/w) + (2h/3w) arctan(w/h) − 25/12."""
    w = _pos(T("the section's width"), w)
    h = _pos(T("the section's height"), h)
    lg = (0.5 * math.log(w * w + h * h) - (w * w / (6 * h * h)) * 0.5 * math.log(1 + h * h / (w * w))
          - (h * h / (6 * w * w)) * 0.5 * math.log(1 + w * w / (h * h)) + (2 * w / (3 * h)) * math.atan(h / w)
          + (2 * h / (3 * w)) * math.atan(w / h) - 25.0 / 12.0)
    return math.exp(lg)


def ring_inductance(radius: float, gmd: float) -> float:
    """The low-frequency self-inductance (H) of a ring of mean radius a whose section has the geometric mean distance g
    from itself: µ₀a(ln(8a/g) − 2) (the mutual inductance of two coaxial circles at the distance g ≪ a, to first order
    in the section; a circle of radius b: µ₀a(ln(8a/b) − 7/4))."""
    a = _pos(T("the ring's radius"), radius)
    g = _pos(T("the geometric mean distance"), gmd)
    if not g < a:
        raise _bad(T("induction: a ring's section must be small against its radius"))
    return MU0 * a * (math.log(8 * a / g) - 2.0)


# ======================================================================================================================
# a ring on a pivoted bar (Lenz's rings): the ring the moving body, the magnet moved by a hand
# ======================================================================================================================

def bar_ring_pose(arm: float, alpha: float):
    """The ring's centre and normal (lab frame) on a bar pivoted about the lab's z axis through the origin, the ring's
    centre at the arm ℓ from the pivot, the bar turned by α: centre ℓ(cos α, sin α, 0), normal (−sin α, cos α, 0) (the
    ring's plane holds the bar and the pivot's axis; at α = 0 its axis is the line x = ℓ, z = 0 along +y)."""
    ca, sa = math.cos(alpha), math.sin(alpha)
    return np.array([arm * ca, arm * sa, 0.0]), np.array([-sa, ca, 0.0])


def bar_ring_flux(source, ring: Winding, arm: float, alpha: float, y: float, pole: float = 1.0,
                  scale: int = 1) -> float:
    """Φ (Wb-turns, positive along the ring's normal) through ``ring`` (a ``Winding`` of circle turns: one turn, or a
    section by its thickness and length) on the bar at ``alpha`` (``bar_ring_pose``) due to an axisymmetric ``source``
    whose centre is at (ℓ, y, 0) on the ring's axis line at α = 0 and whose magnetisation is along +y (``pole`` +1) or
    −y (−1): the magnet's pose in the ring's frame (x radial, y = −ẑ, z the normal), then ``flux_linkage``."""
    _axisymmetric(source, "bar_ring_flux")
    if ring.shape != "circle":
        raise _bad(T("induction: a ring on a bar is a winding of circle turns"))
    c, n = bar_ring_pose(arm, alpha)
    er = np.array([math.cos(alpha), math.sin(alpha), 0.0])
    rel = np.array([arm, float(y), 0.0]) - c
    centre = (float(rel @ er), float(-rel[2]), float(rel @ n))
    pole = 1.0 if pole > 0 else -1.0
    axis = (pole * math.sin(alpha), 0.0, pole * math.cos(alpha))     # +y in the ring's frame
    return flux_linkage(source, ring, centre, axis, scale=scale)


@dataclass
class BarRingTable:
    """Φ(α, y) of a ring on a pivoted bar (``bar_ring_flux``) on a grid, interpolated by a bicubic spline (scipy's
    ``RectBivariateSpline``, s = 0): the EMF −(∂Φ/∂α ω + ∂Φ/∂y v), the bar's torque i ∂Φ/∂α and the magnet's force
    i ∂Φ/∂y all from the derivatives of that one interpolant, so the interpolated system conserves energy exactly.
    ``error``: the measured errors (Wb; Wb per rad; Wb per m) at cell midpoints against direct values (Φ) and against
    central differences of direct values (the derivatives), and the quadrature's at doubled orders."""
    alpha: np.ndarray
    y: np.ndarray
    phi: np.ndarray
    error: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    def __post_init__(self):
        from scipy.interpolate import RectBivariateSpline
        self.alpha = np.asarray(self.alpha, float)
        self.y = np.asarray(self.y, float)
        self.phi = np.asarray(self.phi, float)
        if self.alpha.size < 4 or self.y.size < 4 or np.any(np.diff(self.alpha) <= 0) or np.any(np.diff(self.y) <= 0):
            raise _bad(T("induction: a table's grid must be increasing"))
        self._sp = RectBivariateSpline(self.alpha, self.y, self.phi, kx=3, ky=3, s=0)

    @property
    def range(self):
        return (float(self.alpha[0]), float(self.alpha[-1])), (float(self.y[0]), float(self.y[-1]))

    def __call__(self, alpha, y, d_alpha: int = 0, d_y: int = 0):
        """Φ or its derivative (orders ``d_alpha``, ``d_y``) at (α, y) (refused outside the grid)."""
        (a0, a1), (y0, y1) = self.range
        al, yy = np.asarray(alpha, float), np.asarray(y, float)
        if np.any((al < a0) | (al > a1) | (yy < y0) | (yy > y1)):
            raise coded(ValueError(T("induction: the pose (α {a}, y {y} m) lies outside the ring table's range",
                                     a=float(np.max(np.abs(al))), y=float(np.max(np.abs(yy))))),
                        "induction.out_of_table")
        return self._sp.ev(al, yy, dx=int(d_alpha), dy=int(d_y))


def bar_ring_table(source, ring: Winding, arm: float, alpha, y, pole: float = 1.0, check_every: int = 4,
                   h_alpha: float = 1e-5, h_y: float = 1e-6) -> BarRingTable:
    """Φ(α, y) of ``bar_ring_flux`` at every node of the grid ``alpha`` × ``y``, with the measured errors: at the
    midpoints of every ``check_every``-th cell in each direction the spline's Φ against direct values
    («interpolation_phi») and its ∂Φ/∂α, ∂Φ/∂y against central differences of direct values with steps ``h_alpha``,
    ``h_y`` («interpolation_dalpha», «interpolation_dy»; their own error of order h² and the quadrature's over h is
    far smaller at the default steps), the quadrature at doubled orders at those cells' corners («quadrature_phi»)."""
    _pos(T("the arm"), arm)
    al = np.asarray(alpha, float)
    yy = np.asarray(y, float)
    phi = np.array([[bar_ring_flux(source, ring, arm, a, v, pole) for v in yy] for a in al])
    tab = BarRingTable(al, yy, phi, meta={"ring": ring, "arm": float(arm), "pole": 1.0 if pole > 0 else -1.0})
    k = max(1, int(check_every))
    ia, iy = range(0, al.size - 1, k), range(0, yy.size - 1, k)
    e_p = e_a = e_y = q = 0.0
    f = lambda a, v: bar_ring_flux(source, ring, arm, a, v, pole)
    for i in ia:
        for j in iy:
            am, ym = 0.5 * (al[i] + al[i + 1]), 0.5 * (yy[j] + yy[j + 1])
            e_p = max(e_p, abs(float(tab(am, ym)) - f(am, ym)))
            e_a = max(e_a, abs(float(tab(am, ym, d_alpha=1)) - (f(am + h_alpha, ym) - f(am - h_alpha, ym))
                               / (2 * h_alpha)))
            e_y = max(e_y, abs(float(tab(am, ym, d_y=1)) - (f(am, ym + h_y) - f(am, ym - h_y)) / (2 * h_y)))
            q = max(q, abs(bar_ring_flux(source, ring, arm, al[i], yy[j], pole, scale=2) - phi[i, j]))
    tab.error = {"interpolation_phi": e_p, "interpolation_dalpha": e_a, "interpolation_dy": e_y,
                 "quadrature_phi": q, "phi_scale": float(np.max(np.abs(phi)))}
    return tab


def move_ring_on_bar(table: BarRingTable, inertia: float, path, t_end: float, *, R: float = math.inf, L: float = 0.0,
                     alpha0: float = 0.0, omega0: float = 0.0, i0: float = 0.0, damping: float = 0.0, t_eval=None,
                     rtol: float = 1e-10, atol: float = 1e-14, max_step: float = math.inf) -> dict:
    """Lenz's rings: the bar (moment of inertia ``inertia`` kg m² about its pivot, with its rings) turning by α with
    the rate ω, the ring of ``table`` (resistance ``R`` Ω round it, inf: a cut ring, no current; self-inductance
    ``L`` H, 0: the current follows at once), the magnet moved by a hand along the ring's axis line on the
    prescribed ``path(t) -> (y, v)`` (m, m/s):

        I dω/dt = i ∂Φ/∂α − c ω,   dα/dt = ω,   L di/dt + R i = −∂Φ/∂α ω − ∂Φ/∂y v

    (the torque on the bar and the force on the magnet, i ∂Φ/∂α and i ∂Φ/∂y, from the coenergy ½Li² + iΦ(α, y); ``c``
    = ``damping`` a viscous friction of the pivot, N m s, an idealisation). DOP853 with the ledger in the lab frame as
    integrated states: ½Iω² + ½Li² + ∫Ri² dt + ∫cω² dt = ∫P_hand dt, P_hand = −i ∂Φ/∂y v the hand's power against the
    ring's force on the magnet (the magnet's own kinetic energy apart: its motion is prescribed). The run stops when
    α or y leaves the table («left_table»). Returns arrays t, alpha, omega, i, y, v, emf, torque, force_magnet,
    hand_power and the ledger kinetic, magnetic, heat_ring, heat_pivot, work_hand, residual (the change of kinetic +
    magnetic + heats − work), scale (its largest term)."""
    from scipy.integrate import solve_ivp
    Ib = _pos(T("the moment of inertia"), inertia)
    R = float(R)
    if not (R > 0):
        raise _bad(T("induction: the loop's resistance must be > 0 (inf: open)"))
    L = _pos(T("the inductance"), L, zero=True)
    c = _pos(T("the pivot's damping"), damping, zero=True)
    open_ = math.isinf(R)
    states_i = (not open_) and L > 0
    (a0, a1), (y0, y1) = table.range

    def derivs(a, yv):
        a = min(max(a, a0), a1)
        yv = min(max(yv, y0), y1)
        return float(table(a, yv, d_alpha=1)), float(table(a, yv, d_y=1))

    def current(y_, pa, py, w, v):
        if open_:
            return 0.0
        if states_i:
            return y_[2]
        return -(pa * w + py * v) / R

    def rhs(t, y_):
        a, w = y_[0], y_[1]
        ym, v = path(t)
        pa, py = derivs(a, float(ym))
        i = current(y_, pa, py, w, float(v))
        out = [w, (i * pa - c * w) / Ib]
        if states_i:
            out.append((-pa * w - py * float(v) - R * i) / L)
        out += [0.0 if open_ else R * i * i, c * w * w, -i * py * float(v)]
        return out

    evs = []
    for k, (fn) in enumerate((lambda t, y_: y_[0] - a1, lambda t, y_: a0 - y_[0],
                              lambda t, y_: float(path(t)[0]) - y1, lambda t, y_: y0 - float(path(t)[0]))):
        fn.terminal = True
        fn.direction = 1
        evs.append(fn)
    y_start = float(path(0.0)[0])
    if not (a0 <= alpha0 <= a1 and y0 <= y_start <= y1):
        raise coded(ValueError(T("induction: the pose (α {a}, y {y} m) lies outside the ring table's range",
                                 a=float(alpha0), y=y_start)), "induction.out_of_table")
    y_init = [float(alpha0), float(omega0)] + ([float(i0)] if states_i else []) + [0.0, 0.0, 0.0]
    sol = solve_ivp(rhs, (0.0, t_end), y_init, method="DOP853", rtol=rtol, atol=atol, t_eval=t_eval, events=evs,
                    max_step=max_step)
    if not sol.success:
        raise coded(RuntimeError(T("induction: the motion's integration failed ({msg})", msg=str(sol.message))),
                    "induction.bad_input")
    t = sol.t
    al, w = sol.y[0], sol.y[1]
    pv = [path(x) for x in t]
    ym = np.array([float(p[0]) for p in pv])
    vm = np.array([float(p[1]) for p in pv])
    d = np.array([derivs(a, yv) for a, yv in zip(al, ym)]).reshape(-1, 2)
    pa, py = d[:, 0], d[:, 1]
    if open_:
        i = np.zeros_like(t)
    elif states_i:
        i = sol.y[2]
    else:
        i = -(pa * w + py * vm) / R
    k0 = 3 if states_i else 2
    hr, hp, wh = sol.y[k0], sol.y[k0 + 1], sol.y[k0 + 2]
    kin = 0.5 * Ib * w * w
    mag = 0.5 * L * i * i
    total = kin + mag + hr + hp - wh
    resid = total - total[0]
    scale = max(float(np.max(np.abs(x))) for x in (kin - kin[0], mag - mag[0], hr, hp, wh)) or 1.0
    names = ("alpha above the table", "alpha below the table", "y above the table", "y below the table")
    left = [names[k] for k, te in enumerate(sol.t_events) if len(te)]
    return {"t": t, "alpha": al, "omega": w, "i": i, "y": ym, "v": vm, "emf": -(pa * w + py * vm),
            "torque": i * pa, "force_magnet": i * py, "hand_power": -i * py * vm, "kinetic": kin, "magnetic": mag,
            "heat_ring": hr, "heat_pivot": hp, "work_hand": wh, "residual": resid, "scale": scale,
            "left_table": left}
