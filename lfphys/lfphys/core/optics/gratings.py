# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Diffraction of a plane wave by a one-dimensional periodic structure (a grating): the rigorous coupled-wave
analysis (RCWA), also called the Fourier modal method, for both polarisations, in reflection and in transmission
(Maxwell's equations for linear isotropic media, time factor exp(-i omega t), complex index n = n' + i kappa).

**Geometry and conventions.** The structure is periodic along x with the period d (the grooves run along y), stacked
along z: the incidence medium (index n_in, real) above z = 0, the layers j = 1..L of thicknesses h_j, the exit medium
(index n_out, may absorb) below z = sum h_j. Inside a layer the index depends on x only (``Layer``: a background and
blocks of other media, positions as fractions of the period); a profile that varies with depth (sinusoidal,
triangular or blazed, any relief ``relief``) is sliced into such layers ("staircase"; the slicing is part of the
model and its error is measured by refining it). The incident plane wave lies in the x-z plane at the angle theta
from the normal (towards +x): k_x0 = k0 n_in sin(theta). Order m has k_xm = k_x0 + m 2 pi / d (the grating
equation n sin(theta_m) = n_in sin(theta) + m lambda / d, every medium) and propagates in a lossless medium of index
n when |k_xm| < k0 n. Polarisation ``s`` (TE): E along the grooves (E_y); ``p`` (TM): H along the grooves (H_y).
The conical mounting (a plane of incidence not normal to the grooves) is not covered.

**The method** (Moharam & Gaylord, JOSA 71, 811 (1981); in the stable form of Moharam, Grann, Pommet & Gaylord, JOSA A
12, 1068 (1995), whose texts were not obtained, and of Li, JOSA A 13, 1024 (1996)). In each layer the fields are
Fourier series over the orders m = lo..hi (N of them), z' = k0 z, Kx = diag(k_xm / k0), E the Toeplitz matrix of the
Fourier coefficients of eps = n^2 (eps_{m-n}), A that of 1/eps:

* s: E_y = sum S_m(z) exp(i k_xm x), S'' = -(E - Kx^2) S; the second tangential field -Z0 H_x = -i S';
* p: Z0 H_y = sum U_m(z) exp(i k_xm x), U'' = -A^-1 (1 - Kx E^-1 Kx) U; the second tangential field
  E_x = -i A U'. This is the **inverse rule** for the products of eps with the normal field D_x = eps E_x
  (continuous where eps jumps), [eps E_x] = A^-1 [E_x], and Laurent's rule for eps E_z ([eps E_z] = E [E_z], E_z
  continuous): the correct factorisation of Li, JOSA A 13, 1870 (1996), the same formulation as Lalanne & Morris, JOSA
  A 13, 779 (1996) and Granet & Guizal, JOSA A 13, 1019 (1996) (these texts were not obtained; the formulation is
  derived here from Maxwell's equations as the docstring states). ``tm_rule="laurent"`` uses E^-1 in place of A (the
  original 1981-1995 formulation, which converges slowly for TM, notably for metals: kept for comparison).

The eigenvectors W and the eigenvalues beta^2 of the layer's matrix give the modes exp(+-i beta z'), beta on the
forward branch (Im beta > 0, or Re beta >= 0 for a propagating mode); in a homogeneous medium W = 1 and beta =
sqrt(eps - Kx^2) exactly. The layers are joined by a scattering-matrix recursion (Li 1996's idea): each layer's
forward amplitudes are referred to its top and the backward ones to its bottom, so only the decaying factors
exp(i beta k0 h) appear (an opaque or very thick layer neither overflows nor loses precision), and each interface is
one linear solve of order 2N without inverting the second tangential field's matrix. An order grazing exactly inside a
layer (beta = 0: its forward and backward modes coincide and its field is linear in z, which the basis exp(+-i beta z')
does not hold) is taken with |beta| raised to ``BETA_FLOOR``: a layer's transfer is an even analytic function of beta,
so this moves the result by about BETA_FLOOR^2 (k0 h)^2 plus a round-off of about 1e-16 / BETA_FLOOR, and the result
is continuous through the grazing point (tests).

**Efficiencies.** The reflected (transmitted) efficiency of order m is its time-averaged power flux along z through a
period over the incident one: s: |r_m|^2 Re(beta_m) / beta_0 (|t_m|^2 Re(beta_m^out) / beta_0); p: |r_m|^2 Re(beta_m)
/ beta_0 (|t_m|^2 Re(beta_m^out / eps_out) / (beta_0 / eps_in)), beta in units of k0. ``r`` and ``t`` are the
complex amplitudes of each order at x = 0 and at the planes z = 0 (reflection) and z = sum h_j (transmission): for s
the ratios of E_y, for p r the ratio of H_y (equal to Born & Wolf's r_p of ``interfaces``) and t that of the E
amplitudes (t_H n_in / n_out, as ``interfaces``). For a structure without blocks the zeroth order is
``interfaces.stack`` (tests). Without absorption the truncated system conserves energy exactly (its matrices are
Hermitian in the right products), so sum R + sum T = 1 to round-off at any truncation: the energy balance is no check
of the truncation (a window that leaves out orders still balances; ``estimate`` is the check); with absorption A = 1 -
sum R - sum T is the absorbed fraction (into an absorbing exit medium T of an order is its flux at the last
interface, evanescent orders included, as ``interfaces``). The truncated system is also reciprocal when the
reciprocal run takes the mirrored set of orders (``orders`` as a window (lo, hi)).

**The window of orders.** ``orders`` is M (the orders -M..M) or a window (lo, hi), taken as given. A window that leaves
out an order propagating in the incidence or the exit medium is refused (its efficiency would be missing while the
energy still balances), so ``order`` is 0 outside the window only for orders that do not propagate there. By default
(``None``) the window is widened until its own estimate of the error meets a tolerance. The first try holds every order
that propagates in the incidence medium, the exit medium or any layer's media (by the largest Re n) and ``MARGIN`` = 20
more on each side; it is compared with narrower ones, and while the estimate is above ``tol`` (``TOLERANCE`` = 2e-3 of
the incident flux, for every efficiency) the next window holds half as many orders again, the last ``MAX_ORDERS`` = 401
(400 where the first try holds an even number). A result at that cap (or whose first try already holds nearly as many)
that misses the tolerance is returned with ``converged`` False and its estimate in ``truncation``: it is for the caller
to look at.

The estimate: the change of an efficiency from a window of N' orders to one of N, turned into the error left at N by
the law N^-k, change / ((N / N')^k - 1), k = 1 in p light (metals) and 2 in s light, the slowest measured; the largest
over all orders and over several narrower windows (``LOOK_BACK``). Several and not one: a metal's efficiencies in p light
swing about their limit with the window, so that one change can be small by accident (S38's aluminium lines at the orders
-80..80: a change up to 15 times below the error). In p light with an index that absorbs (Im n above ``ABSORBING`` =
1e-2, in the layers or below them) the first try is compared with three windows (7, 9 and 14 orders beyond the
propagating ones), a later one with the four before it, and the estimate is 1.5 times the largest: a swing sin(pi f m +
phase) / N with the outermost order m, f the ridges' share of the period (a model, not derived), can hide beside a
single window at most fills, beside the three hardly anywhere (tests; review AB3-E-FIX F-1). Elsewhere the first try is
compared with one window (9 orders), a later one with two. **An estimate, not a bound.** A structure without blocks has
no truncation error and is solved once.

**Error.** The truncation (N orders) is the method's only approximation for a lamellar layer. The default window
against explicit windows of 601 orders, on 460 random gratings (metals and dielectrics by round indices, fills
0.02-0.98, periods 0.4-5 wavelengths; ``sources/gratings_2026-12-22.md`` §4.8): 383 came back converged, one of them
with an error above the tolerance (3.3e-3 at an estimate of 1.9e-3: gold in p light, fill 0.857); 77, every one with a
metal in p light, ended at the cap unconverged, 15 of them with an error above the tolerance (up to 3.8e-2), the
others within it. On 131 chosen ones (S38's aluminium lines, sinusoids and steps, dielectric and silicon lamellar
gratings, gold and aluminium ones) the error left is at most 5.8e-4 in p light and 1.9e-3 in s light (four of the
aluminium lines at the cap, unconverged by a cautious estimate). With 20 orders beyond the propagating ones and no
more (the default until 2026-12-26) S38's aluminium lines were up to 9.9e-3 off in p light and Granet's grating
4.6e-3; where that window is enough, as for the dielectric reliefs, the result is the same bit for bit and takes about
1.5 times as long; a metal in p light takes 100 to 401 orders and up to a few seconds.
With explicit ``orders``, ``estimate=True`` returns the largest change of an efficiency when the window is shrunk to
about 3/4 (a change, not the error it leaves, which it may understate several times; nan for a window of fewer than
five orders). Measured (``tests/test_gratings.py``, ``sources/gratings_2026-12-22.md``): a dielectric lamellar grating
(d = 1, lambda = 0.6, n = 1.5, depth 0.6) to 2.1e-5 (s) and 3.6e-5 (p) at 41 orders, 2.6e-6 and 7.2e-6 at 81; a metal
lamellar grating in p light with the inverse rule as 1/N (Granet's gold-like benchmark: 1.7e-3 at 81 orders, 6.3e-4 at
161, 1.6e-4 at 501), while Laurent's rule is still 2e-2 off at 161; the same grating in s light (its -1st order in the
Littrow mounting) to 2.2e-5 at 241 orders; a sliced profile converges in the number of slices too (a dielectric
sinusoid in s light about as slices^-1.5: 2.6e-3, 9.4e-4, 3.4e-4 at 10, 20, 40). **A metal profile sliced into layers
converges slowly in N in p light**, the more slowly the more slices: Maystre & Popov's aluminium sinusoid at 300 nm
with 40 slices gives rho_-1 0.4187 and the reflected sum 0.8902 at 121 orders (off by 0.013 and 0.06 from the integral
method's 0.4320 and 0.9518), 0.4316 and 0.9477 at 1001 (4e-4 and 4e-3), seconds to minutes per point; ``estimate``
flags it (2.2e-2 at 121 orders), and the default window ends at its cap unconverged (0.4281 with 40 slices at 401
orders, the estimate 1.9e-2); in s light the same profile agrees to 1e-4 at 121 orders.

**Rayleigh anomalies.** When an order grazes exactly in the incidence or the exit medium (beta = 0 there, |beta| /
|n| below ``GRAZING``) the efficiencies are continuous (a square-root cusp in the wavelength or the angle, the
Rayleigh type of Wood's anomalies), but the outer medium's plane-wave basis degenerates. ``solve`` then returns the limit: the mean of the
solutions at the wavelengths lambda (1 -+ ``ANOMALY_STEP``), with the grazing order's efficiency 0 (its flux along z
vanishes); ``rayleigh`` lists the grazing orders ((side, m), side "R" or "T") and ``anomaly_spread`` is the largest
difference of an efficiency between the two sides (6e-8 … 2.4e-7 measured, the energy defect A up to 8.5e-8: the
limit's error is of that size).
"""

from __future__ import annotations

import cmath
import math

import numpy as np
from scipy import optimize

from lfphys.codes import coded
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "numerical solution",
    "title": T("Diffraction gratings: the rigorous coupled-wave analysis"),
    "statement": T("Maxwell's equations for a plane wave on a one-dimensional periodic structure (lamellar, "
                   "sinusoidal, triangular and blazed profiles, any relief sliced into layers; dielectrics and "
                   "metals): the directions of the diffraction orders by the grating equation and their efficiencies "
                   "and amplitudes in reflection and transmission, for s (TE) and p (TM) light at any angle of "
                   "incidence in the plane normal to the grooves, by the Fourier modal method with the correct "
                   "factorisation for p light (the inverse rule) and a stable scattering-matrix recursion; the energy "
                   "balance and an estimate of the truncation error."),
    "validity": T("linear isotropic media, an infinitely long and strictly periodic grating, a plane wave; the plane "
                  "of incidence normal to the grooves (no conical mounting); the incidence medium lossless; the "
                  "truncation to N Fourier orders is the method's error, and the energy balance holds at any "
                  "truncation, so it is no check of it (a lamellar dielectric grating to 2e-5 in s and 4e-5 in p "
                  "light at 41 orders; a metal lamellar grating in p light as 1/N: 6e-4 at 161 orders); by default "
                  "the window of orders is widened until the estimated error of every efficiency is at most 2e-3 of "
                  "the incident light, or up to 401 orders, and a result that misses this says so (converged: "
                  "False, with its estimate); the estimate is not a bound (of 383 random gratings reported as "
                  "converged one, of gold in p light, was 3.3e-3 off); a window given explicitly is taken as it is; "
                  "a profile that varies with depth is a staircase of layers whose error falls with their number; a metal "
                  "profile in p light converges slowly in N, the more slowly the more slices (an aluminium sinusoid "
                  "with 40 slices off by 0.013 in an order's efficiency and 0.06 in the reflected sum at 121 orders, "
                  "by 4e-4 and 4e-3 at 1001); at a Rayleigh anomaly (an order grazing exactly in the incidence or "
                  "exit medium) the efficiencies are continuous, and the result is their limit, the mean of the two "
                  "sides 1e-12 away in wavelength (to a few 1e-7)"),
    "basis": [T("Moharam & Gaylord, J. Opt. Soc. Am. 71, 811 (1981); Moharam, Grann, Pommet & Gaylord, J. Opt. Soc. "
                "Am. A 12, 1068 (1995) — the method (texts not obtained; the formulation derived here)"),
              T("Li, J. Opt. Soc. Am. A 13, 1870 (1996) — the factorisation rules; Lalanne & Morris, J. Opt. Soc. Am. "
                "A 13, 779 (1996) and Granet & Guizal, J. Opt. Soc. Am. A 13, 1019 (1996) — p light (texts not "
                "obtained)"),
              T("Li, J. Opt. Soc. Am. A 13, 1024 (1996) — the scattering-matrix recursion (text not obtained)"),
              T("benchmarks: Maystre & Popov, ch. 4, Tables 4.4 and 4.6, and Demésy et al., ch. 5, Table 5.1 (after "
                "Granet, J. Opt. Soc. Am. A 16, 2510 (1999)), in Popov (ed.), Gratings: Theory and Numeric "
                "Applications (Institut Fresnel; 2nd ed. 2014 and 1st ed. 2012)")],
    "conflicts": [],
}

POLS = ("s", "p")
TM_RULES = ("inverse", "laurent")
#: |beta| / |n| below which an order is taken as grazing exactly (a Rayleigh anomaly) in the outer media
GRAZING = 1e-10
#: the relative step of the wavelength to either side of a Rayleigh anomaly (the limit is the mean of the two sides)
ANOMALY_STEP = 1e-12
#: the least |beta| (units of k0) of a mode inside a layer (an order grazing exactly inside a layer)
BETA_FLOOR = 1e-5
#: the orders beyond the propagating ones in the default window's first try, on each side
MARGIN = 20
#: how the estimate looks back, (margins of the narrower windows the first try is compared with, how many windows before
#: a later one it is compared with, the factor on the estimate): in p light with a metal (an index with Im n above
#: ``ABSORBING`` in the layers or below them), and for everything else; module docstring
LOOK_BACK = {"plain": ((9,), 2, 1.0), "metal": ((7, 9, 14), 4, 1.5)}
ABSORBING = 1e-2
#: the default window is widened until the estimated error of every efficiency is at most this
TOLERANCE = 2e-3
#: the most orders the default window is widened to (a first try that holds more is not widened)
MAX_ORDERS = 401
#: the law N^-k by which a change of the window is turned into the error left in it (the slowest measured)
RATE = {"s": 2, "p": 1}


def _check_index(n: complex) -> complex:
    """A passive medium's index n = n' + i kappa: finite, n' >= 0, kappa >= 0, n != 0 (a negative n' with kappa >= 0
    would give Im n^2 < 0, a gain, and the propagation's tests use n')."""
    n = complex(n)
    if not (math.isfinite(n.real) and math.isfinite(n.imag) and n.real >= 0 and n.imag >= 0 and n != 0
            and math.isfinite(abs(n * n))):
        raise ValueError(T("an index must be finite, with Re n ≥ 0, Im n ≥ 0 and n ≠ 0"))
    return n


# --- the structure ----------------------------------------------------------------------------------------------------
class Layer:
    """A layer of the grating region: its ``thickness`` (the length unit of the period and the wavelength), the
    ``background`` index and ``blocks`` of other media, ((start, end, n), ...) with start < end as fractions of the
    period (an end above 1 wraps round; blocks must not overlap). A layer without blocks is homogeneous."""

    def __init__(self, thickness: float, background, blocks=()):
        self.thickness = float(thickness)
        if not (math.isfinite(self.thickness) and self.thickness >= 0):
            raise ValueError(T("a layer's thickness must be finite and ≥ 0"))
        self.background = complex(background)
        bl = []
        for b in blocks:
            a, e, n = float(b[0]), float(b[1]), complex(b[2])
            if not (math.isfinite(a) and math.isfinite(e) and e > a and e - a <= 1.0 + 1e-12):
                raise ValueError(T("a block runs from a start to a larger end within one period (fractions)"))
            s = math.floor(a)
            bl.append((a - s, e - s, n))
        bl.sort(key=lambda t: t[0])
        for (a0, e0, _), (a1, e1, _) in zip(bl, bl[1:]):
            if a1 < e0 - 1e-12:
                raise ValueError(T("the blocks of a layer overlap"))
        if len(bl) > 1 and bl[-1][1] - 1.0 > bl[0][0] + 1e-12:
            raise ValueError(T("the blocks of a layer overlap"))
        for _, _, n in [(0, 0, self.background)] + bl:
            _check_index(n)
        self.blocks = tuple(bl)

    @property
    def uniform(self) -> bool:
        return not self.blocks or all(n == self.background for _, _, n in self.blocks)

    def coefficients(self, h, inverse: bool = False) -> np.ndarray:
        """The Fourier coefficients c_h = int_0^1 f(u) exp(-2 pi i h u) du of f = n^2 (or 1/n^2) at the integers h."""
        h = np.asarray(h, int)
        f = (lambda n: 1.0 / (n * n)) if inverse else (lambda n: n * n)
        fb = f(self.background)
        c = np.where(h == 0, fb, 0.0).astype(complex)
        nz = h != 0
        for a, e, n in self.blocks:
            df = f(n) - fb
            c[~nz] += df * (e - a)
            hh = h[nz]
            c[nz] += df * (np.exp(-2j * math.pi * hh * e) - np.exp(-2j * math.pi * hh * a)) / (-2j * math.pi * hh)
        return c

    def params(self) -> dict:
        return {"thickness": self.thickness, "background": [self.background.real, self.background.imag],
                "blocks": [[a, e, n.real, n.imag] for a, e, n in self.blocks]}


def lamellar(depth: float, fill: float, n_ridge, n_groove, shift: float = 0.0) -> list:
    """A lamellar (binary) grating: one layer of thickness ``depth`` with ridges of index ``n_ridge`` over the fraction
    ``fill`` of the period starting at ``shift`` (a fraction), grooves of ``n_groove``."""
    if not 0 <= fill <= 1:
        raise ValueError(T("the fill factor lies in [0, 1]"))
    if fill == 1:
        return [Layer(depth, n_ridge)]
    return [Layer(depth, n_groove, ((shift, shift + fill, n_ridge),) if fill > 0 else ())]


def _slices(depth, slices):
    if int(slices) != slices or slices < 1:
        raise ValueError(T("the number of slices is a whole number ≥ 1"))
    if not depth > 0:
        raise ValueError(T("a relief's depth must be > 0"))
    s = int(slices)
    return [(depth / s, depth * (1 - (k + 0.5) / s)) for k in range(s)]


def sinusoidal(depth: float, n_ridge, n_groove, slices: int) -> list:
    """A sinusoidal relief of peak-to-valley ``depth``, height h(u) = depth (1 + cos 2 pi u) / 2 above the groove
    bottoms, ``n_ridge`` below the surface and ``n_groove`` above it, sliced into ``slices`` layers of equal thickness
    from the crests down (each layer's ridge is where h exceeds its mid-level, exactly)."""
    out = []
    for h, y in _slices(depth, slices):
        a = math.acos(2 * y / depth - 1) / (2 * math.pi)  # h(u) > y for |u| < a
        out.append(Layer(h, n_groove, ((-a, a, n_ridge),)))
    return out


def triangular(depth: float, apex: float, n_ridge, n_groove, slices: int) -> list:
    """A triangular relief of ``depth``: h rises linearly from 0 at u = 0 to ``depth`` at u = ``apex`` (a fraction of
    the period, 0 < apex <= 1) and falls back to 0 at u = 1; apex = 1 is the sawtooth with a vertical back facet (the
    blazed grating; its facet's angle atan(depth / (apex d))), apex = 1/2 the symmetric one. Sliced as
    ``sinusoidal``."""
    if not 0 < apex <= 1:
        raise ValueError(T("the apex lies in (0, 1]"))
    out = []
    for h, y in _slices(depth, slices):
        f = y / depth
        out.append(Layer(h, n_groove, ((apex * f, apex + (1 - apex) * (1 - f), n_ridge),)))
    return out


def relief(depth: float, height, n_ridge, n_groove, slices: int, samples: int = 4096) -> list:
    """Any relief: ``height(u)`` (u in [0, 1), a fraction of the period; vectorised) between 0 and ``depth``, the
    ridge medium below it; each slice's ridges are where the height exceeds the slice's mid-level, the crossings found
    on ``samples`` points and refined by Brent's method (a crossing between two samples closer than the sampling is
    missed: the caller's resolution)."""
    u = (np.arange(samples) + 0.5) / samples
    hs = np.asarray(height(u), float)
    if np.any(~np.isfinite(hs)) or hs.min() < -1e-12 * depth or hs.max() > depth * (1 + 1e-12):
        raise ValueError(T("the relief's height must lie between 0 and its depth"))
    out = []
    for th, y in _slices(depth, slices):
        g = hs - y
        inside = g > 0
        if inside.all():
            out.append(Layer(th, n_ridge))
            continue
        if not inside.any():
            out.append(Layer(th, n_groove))
            continue
        k0 = int(np.argmin(inside))  # a point outside: walk once round the period from there
        blocks, start = [], None
        for i in range(1, samples + 1):
            j0, j1 = (k0 + i - 1) % samples, (k0 + i) % samples
            if inside[j0] != inside[j1]:
                ua, ub = u[j0], u[j1] + (1.0 if j1 < j0 else 0.0)
                x = optimize.brentq(lambda v: float(height(np.asarray([v % 1.0]))[0]) - y, ua, ub, xtol=1e-15)
                if inside[j1]:
                    start = x
                else:
                    blocks.append((start, x if x > start else x + 1.0, n_ridge))
        out.append(Layer(th, n_groove, tuple(blocks)))
    return out


def flipped(layers) -> list:
    """The same layers in the reverse order (light from the other side)."""
    return list(reversed(list(layers)))


# --- directions -------------------------------------------------------------------------------------------------------
def grating_equation(period: float, wavelength: float, n_in: float, theta: float, m, n: float | None = None):
    """n sin(theta_m) = n_in sin(theta) + m lambda / d: sin(theta_m) of the orders ``m`` in a medium of real index
    ``n`` (default n_in); |sin| > 1 is an evanescent order."""
    n = n_in if n is None else n
    return (n_in * math.sin(theta) + np.asarray(m, float) * wavelength / period) / n


# --- the solution -----------------------------------------------------------------------------------------------------
def _forward(b):
    """beta on the forward branch: Im beta > 0, or Re beta >= 0 where Im is round-off of |beta|."""
    b = np.asarray(b, complex)
    tiny = np.abs(b.imag) <= 8 * np.finfo(float).eps * np.abs(b)
    flip = np.where(tiny, b.real < 0, b.imag < 0)
    return np.where(flip, -b, b)


def _window(orders):
    if isinstance(orders, (tuple, list)) and len(orders) == 2:
        lo, hi = int(orders[0]), int(orders[1])
    else:
        if int(orders) != orders or orders < 0:
            raise ValueError(T("orders: a whole number M ≥ 0 (orders −M…M) or a window (lo, hi)"))
        lo, hi = -int(orders), int(orders)
    if not lo <= 0 <= hi:
        raise ValueError(T("the window of orders must contain the incident order 0"))
    return lo, hi


def _floor(beta, floor):
    """|beta| raised to ``floor`` (an order grazing inside a layer; module docstring)."""
    return np.where(np.abs(beta) < floor, floor, beta) if floor else beta


def _modes(eps_mat, a_mat, kx, pol, rule, homog_eps=None, floor=0.0):
    """(W, V, beta) of a layer: W the modes' first tangential field (E_y or Z0 H_y), V their second (-Z0 H_x or E_x)
    for a forward mode, beta in units of k0 (|beta| at least ``floor``)."""
    N = kx.size
    if homog_eps is not None:
        beta = _floor(_forward(np.sqrt(homog_eps - kx * kx + 0j)), floor)
        W = np.eye(N, dtype=complex)
        V = np.diag(beta if pol == "s" else beta / homog_eps)
        return W, V, beta
    K = np.diag(kx)
    if pol == "s":
        M = eps_mat - K @ K
        if np.all(np.abs(M - M.conj().T) <= 1e-14 * np.abs(M).max()):
            q2, W = np.linalg.eigh(0.5 * (M + M.conj().T))
            q2, W = q2.astype(complex), W.astype(complex)
        else:
            q2, W = np.linalg.eig(M)
        beta = _floor(_forward(np.sqrt(q2 + 0j)), floor)
        return W, W * beta, beta
    P = a_mat if rule == "inverse" else np.linalg.inv(eps_mat)
    M = np.linalg.solve(P, np.eye(N) - K @ np.linalg.solve(eps_mat, K))
    q2, W = np.linalg.eig(M)
    beta = _floor(_forward(np.sqrt(q2 + 0j)), floor)
    return W, (P @ W) * beta, beta


def _span(kx0: float, q: float, n: float):
    """The orders m with |kx0 + m q| < n (propagating in a lossless medium of index n): (first, last)."""
    lo = math.ceil((-n - kx0) / q)
    hi = math.floor((n - kx0) / q)
    while abs(kx0 + lo * q) >= n and lo <= hi:
        lo += 1
    while abs(kx0 + hi * q) >= n and hi >= lo:
        hi -= 1
    return lo, hi


def solve(layers, period: float, wavelength: float, n_in, n_out, theta: float = 0.0, pol: str = "s", orders=None,
          tm_rule: str = "inverse", estimate: bool = False, tol: float | None = None) -> dict:
    """The diffraction of a plane wave by ``layers`` (``Layer`` list from the incidence side; thicknesses, ``period``
    and ``wavelength`` in one length unit) between the incidence medium ``n_in`` (real) and the exit medium ``n_out``
    (may absorb), at the angle ``theta`` (rad, |theta| < pi/2) in the plane normal to the grooves, polarisation ``pol``
    ("s": E along the grooves, "p": H along them), the orders ``orders`` (M: −M…M, or a window (lo, hi) containing 0
    and every order propagating in the incidence and the exit medium; None: a window widened until the estimated error of
    every efficiency is at most ``tol``, by default ``TOLERANCE``, or it holds ``MAX_ORDERS``: module docstring, «The
    window of orders»), p light by ``tm_rule`` ("inverse": the correct factorisation; "laurent": the original one, for
    comparison).

    Returns a dict: ``orders`` (m), ``kx`` (k_xm / k0), ``R``, ``T`` (efficiencies, 0 for evanescent orders), ``r``,
    ``t`` (complex amplitudes, module docstring), ``prop_r``, ``prop_t`` (propagating), ``angle_r``, ``angle_t``
    (rad from the normal, sign of k_x; nan where evanescent), ``sum_R``, ``sum_T``, ``A`` (1 − sum R − sum T: the
    absorbed fraction, round-off without absorption), the inputs, ``rayleigh`` (the orders grazing exactly in the outer
    media, (side, m); the result is then the limit, module docstring) and ``anomaly_spread`` (0.0 without them).

    The truncation: with ``orders`` None always ``truncation`` (the estimated error of the efficiencies),
    ``truncation_window`` (the next narrower window it was taken from; None for a structure without blocks, which has no
    truncation error), ``tolerance`` and ``converged`` (False: the widest window allowed did not reach the tolerance, the
    result is the best one computed and ``truncation`` says how far off it may be); with explicit ``orders`` and
    ``estimate`` ``truncation`` (the largest change of an efficiency with about 3/4 of the window: a change, which may
    understate the error several times, not the error; nan for fewer than five orders) and ``truncation_window``."""
    if pol not in POLS:
        raise ValueError(T("pol must be s or p"))
    if tm_rule not in TM_RULES:
        raise ValueError(T("tm_rule: inverse or laurent"))
    if not (period > 0 and wavelength > 0 and math.isfinite(period) and math.isfinite(wavelength)):
        raise ValueError(T("the period and the wavelength must be > 0"))
    if not abs(theta) < math.pi / 2:
        raise ValueError(T("the angle of incidence must lie in (−90°, 90°)"))
    nin = complex(n_in)
    if nin.imag != 0:
        raise coded(ValueError(T("the grating's incidence medium must be lossless (a real index)")),
                    "optics.absorbing_incidence")
    nin = nin.real
    if not (nin > 0 and math.isfinite(nin)):
        raise ValueError(T("the incidence index must be > 0"))
    nout = _check_index(n_out)
    if tol is not None and (orders is not None or not (isinstance(tol, (int, float)) and 0 < tol < math.inf)):
        raise ValueError(T("tol: a number > 0, the tolerance of the default window (orders=None) only"))
    layers = list(layers)
    for L in layers:
        if not isinstance(L, Layer):
            raise ValueError(T("layers: a list of gratings.Layer"))
    kx0, q = nin * math.sin(theta), wavelength / period
    # the orders that propagate in the incidence or the exit medium (an absorbing exit: as prop_t)
    need = [_span(kx0, q, nin)]
    if nout.real > 0:
        a, b = _span(kx0, q, nout.real)
        m = np.arange(a, b + 1)
        bo = _forward(np.sqrt(nout * nout - (kx0 + m * q) ** 2 + 0j))
        m = m[bo.real > np.abs(bo.imag)]
        if m.size:
            need.append((int(m.min()), int(m.max())))
    p_lo, p_hi = min(x[0] for x in need), max(x[1] for x in need)
    if orders is None:
        media = [n for L in layers for n in [L.background] + [b[2] for b in L.blocks]] + [nout]
        a, b = _span(kx0, q, max([nin] + [n.real for n in media]))
        look = LOOK_BACK["metal" if pol == "p" and any(n.imag > ABSORBING for n in media) else "plain"]
        return _widened(lambda lo, hi: _limit(layers, period, wavelength, nin, nout, theta, pol, lo, hi, tm_rule),
                        min(a, p_lo, 0), max(b, p_hi, 0), RATE[pol], TOLERANCE if tol is None else float(tol), look,
                        all(L.uniform for L in layers))
    lo, hi = _window(orders)
    if p_lo < lo or p_hi > hi:
        raise ValueError(T("the window of orders {lo:d}…{hi:d} leaves out orders that propagate in the incidence "
                           "or the exit medium ({p_lo:d}…{p_hi:d})", lo=lo, hi=hi, p_lo=p_lo, p_hi=p_hi))
    res = _limit(layers, period, wavelength, nin, nout, theta, pol, lo, hi, tm_rule)
    if estimate:
        span = hi - lo
        if span < 4:
            res["truncation"], res["truncation_window"] = float("nan"), None
            return res
        cut = max(1, int(round(span / 8)))
        lo2, hi2 = min(lo + cut, 0), max(hi - cut, 0)
        r2 = _limit(layers, period, wavelength, nin, nout, theta, pol, lo2, hi2, tm_rule)
        sel = slice(lo2 - lo, hi2 - lo + 1)
        res["truncation"] = float(max(np.max(np.abs(res["R"][sel] - r2["R"])),
                                      np.max(np.abs(res["T"][sel] - r2["T"]))))
        res["truncation_window"] = (lo2, hi2)
    return res


def _change(a: dict, b: dict) -> float:
    """The largest difference of an efficiency between two results, ``b``'s window inside ``a``'s."""
    i = b["window"][0] - a["window"][0]
    sel = slice(i, i + b["R"].size)
    return float(max(np.max(np.abs(a["R"][sel] - b["R"])), np.max(np.abs(a["T"][sel] - b["T"]))))


def _widened(run, lo: int, hi: int, rate: int, tol: float, look, exact: bool) -> dict:
    """The default window's result (module docstring, «The window of orders»): ``run(lo, hi)`` solves with a window;
    lo…hi are the orders that propagate somewhere, ``rate`` the k of the law N^-k, ``look`` a row of ``LOOK_BACK``,
    ``exact`` a structure without blocks (its orders do not couple: no truncation error)."""
    checks, back, factor = look
    e = MARGIN
    res = run(lo - e, hi + e)
    if exact:
        res.update(truncation=0.0, truncation_window=None, tolerance=tol, converged=True)
        return res
    narrower = [run(lo - c, hi + c) for c in checks]
    while True:
        N = res["orders"].size
        est = factor * max(_change(res, r) / ((N / r["orders"].size) ** rate - 1) for r in narrower[-back:])
        res.update(truncation=est, truncation_window=narrower[-1]["window"], tolerance=tol, converged=est <= tol)
        # half as many orders again, the outermost ones' parity changed; straight to the cap where that would leave
        # less than a quarter to it
        step, left = int(round(N / 4)), (MAX_ORDERS - N) // 2
        step += 1 - step % 2
        if 1.25 * (N + 2 * step) > MAX_ORDERS:
            step = left
        if res["converged"] or step < N / 20:
            return res
        e += step
        narrower.append(res)
        res = run(lo - e, hi + e)


def _limit(layers, period, wavelength, nin, nout, theta, pol, lo, hi, rule):
    """``_solve``, or at a Rayleigh anomaly the mean of the two sides (module docstring)."""
    m = np.arange(lo, hi + 1)
    kx = nin * math.sin(theta) + m * (wavelength / period)
    b_in = np.sqrt(nin * nin - kx * kx + 0j)
    b_out = _forward(np.sqrt(nout * nout - kx * kx + 0j))
    g_in, g_out = np.abs(b_in) < GRAZING * nin, np.abs(b_out) < GRAZING * abs(nout)
    if not (g_in.any() or g_out.any()):
        return _solve(layers, period, wavelength, nin, nout, theta, pol, lo, hi, rule)
    a, b = (_solve(layers, period, wavelength * (1 + s * ANOMALY_STEP), nin, nout, theta, pol, lo, hi, rule)
            for s in (-1, 1))
    res = dict(a)
    for k in ("R", "T", "r", "t"):
        res[k] = 0.5 * (a[k] + b[k])
    res["R"] = np.where(g_in, 0.0, res["R"])
    res["T"] = np.where(g_out, 0.0, res["T"])
    res["kx"] = kx
    res["prop_r"] = np.abs(kx) < nin
    res["prop_t"] = (b_out.real > np.abs(b_out.imag)) & (np.abs(kx) < nout.real)
    with np.errstate(invalid="ignore"):
        res["angle_r"] = np.where(res["prop_r"], np.arcsin(np.clip(kx / nin, -1, 1)), np.nan)
        res["angle_t"] = np.where(res["prop_t"], np.arcsin(np.clip(kx / nout.real, -1, 1)), np.nan)
    res["sum_R"], res["sum_T"] = float(res["R"].sum()), float(res["T"].sum())
    res["A"] = 1.0 - res["sum_R"] - res["sum_T"]
    res["wavelength"] = wavelength
    res["rayleigh"] = [("R", int(x)) for x in m[g_in]] + [("T", int(x)) for x in m[g_out]]
    res["anomaly_spread"] = float(max(np.max(np.abs(a["R"] - b["R"])), np.max(np.abs(a["T"] - b["T"]))))
    return res


def _solve(layers, period, wavelength, nin, nout, theta, pol, lo, hi, rule):
    m = np.arange(lo, hi + 1)
    N = m.size
    kx = nin * math.sin(theta) + m * (wavelength / period)  # k_xm / k0
    k0 = 2 * math.pi / wavelength
    eps_in, eps_out = nin * nin + 0j, nout * nout
    h = np.subtract.outer(m, m)
    regions = [_modes(None, None, kx, pol, rule, eps_in) + (np.ones(N),)]
    for L in layers:
        if L.uniform:
            W, V, beta = _modes(None, None, kx, pol, rule, L.background ** 2, floor=BETA_FLOOR)
        else:
            cf = L.coefficients(np.arange(-(N - 1), N))
            E = cf[h + N - 1]
            A = L.coefficients(np.arange(-(N - 1), N), inverse=True)[h + N - 1] if pol == "p" else None
            W, V, beta = _modes(E, A, kx, pol, rule, floor=BETA_FLOOR)
        X = np.exp(1j * beta * k0 * L.thickness)
        regions.append((W, V, beta, X))
    regions.append(_modes(None, None, kx, pol, rule, eps_out) + (np.ones(N),))
    b_in, b_out = regions[0][2], regions[-1][2]
    i0 = -lo
    a0 = np.zeros(N, complex)
    a0[i0] = 1.0
    eye = np.eye(N)
    tuu = a0.copy()          # forward amplitudes at the bottom of the current region for the incident a0
    Rud = np.zeros((N, N), complex)
    rdu = np.zeros(N, complex)  # reflected amplitudes at z = 0
    Tdd = eye.astype(complex)
    for j in range(len(regions) - 1):
        Wj, Vj = regions[j][0], regions[j][1]
        Wn, Vn, _, Xn = regions[j + 1]
        G = np.block([[Wn, -Wj @ (Rud + eye)], [Vn, -Vj @ (Rud - eye)]])
        rhs = np.concatenate([np.concatenate([Wj @ tuu, Vj @ tuu])[:, None],
                              np.vstack([-Wn * Xn, Vn * Xn])], axis=1)
        try:
            sol = np.linalg.solve(G, rhs)
        except np.linalg.LinAlgError:
            sol = np.full(rhs.shape, np.nan, complex)
        p1, P2, q1, Q2 = sol[:N, 0], sol[:N, 1:], sol[N:, 0], sol[N:, 1:]
        rdu = rdu + Tdd @ q1
        Tdd = Tdd @ Q2
        tuu = Xn * p1
        Rud = Xn[:, None] * P2
    r, t_amp = rdu, tuu
    if not (np.all(np.isfinite(r)) and np.all(np.isfinite(t_amp))):
        raise coded(ValueError(T("the method's linear system is singular or its amplitudes are not finite at λ = "
                                 "{wavelength} and θ = {theta} rad; change the wavelength or the angle slightly",
                                 wavelength=wavelength, theta=theta)), "gratings.singular_system")
    b0 = b_in[i0].real
    R = np.abs(r) ** 2 * b_in.real / b0
    if pol == "s":
        Tt = np.abs(t_amp) ** 2 * b_out.real / b0
        t_rep = t_amp
    else:
        Tt = np.abs(t_amp) ** 2 * (b_out / eps_out).real / (b0 / eps_in.real)
        t_rep = t_amp * nin / nout
    prop_r = np.abs(kx) < nin
    prop_t = (b_out.real > np.abs(b_out.imag)) & (np.abs(kx) < nout.real)
    R = np.where(prop_r, R, 0.0)
    Tt = np.where(b_out.real > 0, Tt, 0.0)
    with np.errstate(invalid="ignore"):
        ang_r = np.where(prop_r, np.arcsin(np.clip(kx / nin, -1, 1)), np.nan)
        ang_t = np.where(prop_t, np.arcsin(np.clip(kx / nout.real, -1, 1)), np.nan)
    sR, sT = float(R.sum()), float(Tt.sum())
    return {"orders": m, "kx": kx, "R": R, "T": Tt, "r": r, "t": t_rep, "prop_r": prop_r, "prop_t": prop_t,
            "angle_r": ang_r, "angle_t": ang_t, "sum_R": sR, "sum_T": sT, "A": 1.0 - sR - sT, "rayleigh": [],
            "anomaly_spread": 0.0,
            "pol": pol, "tm_rule": rule, "period": period, "wavelength": wavelength, "theta": theta,
            "n_in": nin, "n_out": nout, "window": (lo, hi)}


def order(result: dict, m: int, side: str = "T") -> float:
    """The efficiency of order ``m`` (``side`` "R" or "T") in a result of ``solve`` (0 outside its window: ``solve``
    refuses a window that leaves out an order propagating in the incidence or the exit medium)."""
    lo, hi = result["window"]
    return float(result[side][m - lo]) if lo <= m <= hi else 0.0
