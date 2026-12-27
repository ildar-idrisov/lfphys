# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A bar magnet that obeys its material's demagnetisation curve and feels its neighbours (AB3 design S29 §4.3, step
E-MAG-C). SI units: m, T (B, and J = µ₀M), A/m (H), N, N·m.

A rigid magnet of ``core.em.magnetic_field`` has one magnetisation everywhere, whatever happens round it. A real one is
weakened by its own field H, which points against J and is strongest at the poles; a school's AlNiCo bar keeps 0.80 of its
remanence on the average and 0.3 at its pole faces, and a like pole pushed against it weakens it for good. Here:

- ``MagnetMaterial(curve, mu_rec)``: J along the easy axis against H there: the major demagnetisation curve from
  saturation, and *recoil lines*. A cell whose field has once been as low as ``low`` and rises again goes up a straight
  line of the slope (µ_rec − 1)µ₀ from the curve's point at ``low`` until it meets the curve: J(H; low) = min(curve(H),
  curve(low) + (µ_rec − 1)µ₀(H − low)). Curves with their sources: ``core.data_alloys.magnet_curve``.
- ``BarMagnet(size, material, centre, axis)``: a cuboid cut into cuboid cells magnetised along its axis, thinner towards
  its faces, each with its J, its H and the lowest H it has met. It is a source of ``core.em.magnetic_field`` (``B``,
  ``inside``, ``skin``): it goes into a ``Field``, field lines, the force on a coil or a wire.
- ``equilibrate(bars, H_ext)``: every cell's H = the field of all the bars' charges + the outer field, J = J(H; low) at once;
  returns the bars with their new states (the arguments keep theirs, so a history can be branched).
- ``pull(bar, field)``: the force on a bar from its magnetic charges in the others' field; ``load``: with its torque.

    alnico = MagnetMaterial.named("alnico5_cast")
    a, = equilibrate([BarMagnet((0.006, 0.015, 0.060), alnico)])                 # out of its magnetiser, alone
    pair = lambda a, b, g: equilibrate([a.at((0, 0, -0.03 - g / 2)), b.at((0, 0, 0.03 + g / 2), axis=(0, 0, -1))])
    b1, b2 = pair(a, a, 0.010)                                                   # like poles, 10 mm apart: first approach
    F = pull(b2, b1)                                                             # N, three numbers
    c1, c2 = pair(*pair(a, a, 0.001), 0.010)                                     # pushed to 1 mm before: 21 % less

**The state.** A bar begins saturated in a closed magnetic circuit (J = B_r, H = 0 everywhere). ``equilibrate([bar])`` takes
it out into open air. Before that it has no field to ask for (``permanent_magnet.not_settled``). A path of states matters
only through the lowest field each cell has met: as long as every cell's field only falls (a like pole coming nearer) one
step and many give the same.

**The equations.** On the interface between two cells one above the other, and on the pole faces, the charge density is the
jump of J/µ₀; H of an evenly charged rectangle is a sum over its corners of an arctangent (along the axis) and logarithms
(across it). Neighbouring cells share corners, so a bar of n₁n₂n₃ cells costs (n₁+1)(n₂+1)(n₃+1) corners a place. H is
taken at the cells' centres. The set's mirror planes are found and only one cell of every group of mirror images is solved
for: a pair of bars pole to pole or side by side is 384 unknowns instead of 3072. Newton's method with the step shortened
until the residual falls; when a kink of the law (a knee, a recoil line's end) stops it, sweeps that solve one cell's
equation at a time: they always lead back, because J rises with H and each cell's own field opposes its J.

**What is left out.** The magnetisation across the axis (with µ_rec in every direction the flux through the middle of an
AlNiCo-like bar changes by 0.6 %, B 10 mm before its pole by 4 %: the design's check); temperature, time (magnetic
viscosity), eddy currents; the recoil line's own narrow loop; what J does above B_r where H points along it (two AlNiCo
bars that attract each other less than 3 mm apart: J is held at the curve's end, a real alloy's goes on rising a little).
The curve is a typical one of the alloy, not of a certain magnet: what a real school bar loses is a **hypothesis** until one
is measured.

**What the cells do.** The errors fall as 1/n² in every direction. The school's AlNiCo bar with the default cells: its
moment 0.2 % and the forces between two, pole to pole or side by side, 0.4 % from the limit at 10 mm, 0.9 % at 1 mm; B
0.1 % at 10 mm, 1.3 % at 0.5 mm before the pole; with ``cells=(6, 12, 72)`` 0.2, 0.4 and 0.6 %. The shorter a piece cut
from it, the more: a quarter's moment 1.6 % (0.6 %). Ferrite 0.2 % (like poles 1 mm apart, and after that; else 0.05 %),
NdFeB 0.05 %; two like NdFeB poles 1 mm apart lie so near the end of their line that thinner cells find the first ones
beyond it (refused). Within about a cell (2 mm in the middle, 0.5 mm at an edge) of a side face B shows the cells.

**The same on another machine.** The state solves its equations to 10⁻¹² of B_r; a shake of all the inputs by a few 10⁻¹⁵
moves J by 10⁻¹⁴ T and a force by 10⁻¹² N. Compare forces to 10⁻⁶ of themselves.

Design: lfphys/sources/explore_AB3_2026-12-25_design.md, S29 §4.3, §5.3; prototypes cells.py, s29_magnets.py in
lfphys/sources/explore_AB3_2026-12-25/. Checks and numbers: lfphys/sources/permanent_magnet_2026-12-26.md."""

from __future__ import annotations

import math

import numpy as np
from scipy import constants as sc
from scipy import sparse
from scipy.interpolate import PchipInterpolator

from ...codes import coded
from ...core import data_alloys
from ...core.em import magnetic_field as mf
from ...i18n import T

__all__ = ["MagnetMaterial", "BarMagnet", "equilibrate", "pull", "load", "source"]

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("A bar magnet with its material's demagnetisation curve"),
    "statement": T("A cuboid magnet cut into cells magnetised along its axis; in each cell the polarisation follows the "
                   "material's demagnetisation curve in the field of all the magnets' charges and of outer sources, or, "
                   "once that field has been lower, a straight recoil line from the lowest point met up to the curve: the "
                   "weakening by the magnet's own poles, by a like pole pushed against it, by cutting it, and what of it "
                   "is lost for good; the forces and torques from the charges."),
    "validity": T("polarisation along the axis only (it is left out that a side field turns or strengthens it); a "
                  "typical curve of the alloy at room temperature, no time and no temperature dependence; recoil lines "
                  "straight, without their narrow loops; a bar saturated in a closed circuit at the start; fields below "
                  "the curve's end refused; where the field points along it, an AlNiCo's J is held at the remanence and a "
                  "straight line goes on; with the default cells the forces between two school AlNiCo bars to 0.4 % at 10 mm, "
                  "0.9 % at 1 mm (ferrite 0.2 %, NdFeB 0.05 %), within about a cell of a side face B shows the cells"),
    "basis": ["J. D. Jackson, Classical Electrodynamics, 3rd ed. (1999), §5.9 (magnetic charge densities; named, not read)",
              "G. Akoun, J.-P. Yonnet, IEEE Trans. Magn. 20, 1962 (1984) (the force between cuboid magnets; derived again "
              "here; named, not read)",
              T("Demagnetisation curves and recoil permeabilities: lfphys.core.data_alloys (Arnold Magnetic Technologies, "
                "Eclipse Magnetics, supermagnete)")],
    "conflicts": [T("lfphys.core.em.magnetic_field.Magnet: one rigid magnetisation; for a school's AlNiCo bar with the right "
                    "moment it gives 31 % more field 10 mm before the pole and between two bars 10 mm apart 48 % more force "
                    "if they attract, 98 % more if they repel"),
                  T("a real magnet: its own curve, its magnetisation across the axis, its corners and its temperature are not "
                    "modelled; what it loses for good is a hypothesis until a bar is measured")],
}

MU0 = sc.mu_0
_FIELD = 1.0 / (4 * math.pi * MU0)       # H (A/m) of a charge density σ (T): σ/(4πµ₀) times the corner sums
_TAIL = 0.05                             # a curve is continued straight to J = 0 if that lengthens it by less than this share
_LINE = 1e-6                             # m: how near a cell's edge line its logarithm is cut off
_FAR = 0.8                               # the far sum begins at this share of the bar's largest side from its surface


def _bad(text, **data):
    return coded(ValueError(text), "permanent_magnet.bad_input", **data)


# ======================================================================================================================
# the material
# ======================================================================================================================

class MagnetMaterial:
    """The law J(H; low) of a permanent-magnet material along its easy axis.

    ``curve``: the demagnetisation curve (H in A/m rising to 0, B in T), as ``core.data_alloys.magnet_curve`` gives it; or
    a number, the remanence B_r (T): the straight recoil line J = B_r + (µ_rec − 1)µ₀H. ``mu_rec``: the recoil permeability
    (relative, ≥ 1). ``straight``: the points are joined by straight pieces (a ferrite's knee), otherwise by a cubic that
    keeps J rising (PCHIP).

    ``H_min`` (A/m, < 0): the lowest field for which the data hold; a cell below it is refused by ``equilibrate``
    (``permanent_magnet.off_curve``). By default the curve's first point; a curve that ends in its steep fall (at H_cB, B =
    0) goes on with its last slope down to J = 0 if that is less than a twentieth of its length (Alnico 5: 0.2 of 51
    kA/m). A line given by its remanence has no end of its own: its H_min must be said (−inf: a line without an end, *an
    idealisation* that no material has)."""

    def __init__(self, curve, mu_rec: float, *, H_min: float | None = None, straight: bool = False, name: str | None = None):
        self.mu_rec, self.name = mf._number(T("the recoil permeability"), mu_rec), name
        if not self.mu_rec >= 1.0:
            raise _bad(T("a magnet's material: the recoil permeability must be 1 or more"))
        self.chi = self.mu_rec - 1.0
        self.straight = bool(straight)
        points = mf._numbers(curve)
        if points.ndim == 0:
            Br = mf._number(T("the remanence"), curve, positive=True)
            if H_min is None:
                raise _bad(T("a magnet's material: a straight line given by its remanence needs the lowest field H_min for "
                             "which it holds"))
            H, J = np.array([-1e6, 0.0]), np.array([Br - self.chi * MU0 * 1e6, Br])
            self.curve, self.straight, end = None, True, -math.inf
        else:
            H, B = points if points.ndim == 2 and len(points) == 2 else (np.empty(0),) * 2
            J = B - MU0 * H
            if len(H) < 2 or not np.all(np.isfinite(J)) or H[-1] != 0 \
                    or not np.all(np.diff(H) > 0) or not J[0] >= -1e-9 or np.any(np.diff(J) < -1e-9 * J[-1]) or not J[-1] > 0:
                raise _bad(T("a magnet's material: a demagnetisation curve is two or more points (H, B) with H rising to 0 and "
                             "a polarisation B − µ₀H ≥ 0 that does not fall as H rises"))
            self.curve, end = (H.copy(), B.copy()), H[0]
            J = np.maximum.accumulate(np.maximum(J, 0.0))
            tail = J[0] * (H[1] - H[0]) / (J[1] - J[0]) if J[1] > J[0] else math.inf
            if 0 < tail < _TAIL * -H[0]:
                H, J = np.concatenate([[H[0] - tail], H]), np.concatenate([[0.0], J])
                end = H[0]
        least = mf._numbers(end if H_min is None else H_min)
        self.H_min = float(least) if least.ndim == 0 else math.nan
        if not end <= self.H_min < 0:
            raise _bad(T("a magnet's material: H_min must be below 0 and not below the curve's own end"))
        self.Br = float(J[-1])
        self._H, self._J = H, J
        self._s = np.diff(J) / np.diff(H)
        if self.straight:
            self._ends = (float(self._s[0]), float(self._s[-1]))
        else:
            self._p = PchipInterpolator(H, J)
            self._d = self._p.derivative()
            self._ends = (float(self._d(H[0])), max(float(self._d(0.0)), 0.0))

    @classmethod
    def named(cls, name: str) -> "MagnetMaterial":
        """A material of ``core.data_alloys.magnet_curve``: "alnico5_cast", "alnico5_sintered" (with "_low": the other end of
        what its row can mean), "ferrite_y30" (with "_low", "_high": the ends of its band), "ndfeb_n42": a line, refused
        beyond the least coercivity its sheets print."""
        H, B, mu_rec = data_alloys.magnet_curve(name)
        end = max(H[0], -data_alloys.NDFEB_N42["Hcj_min"]) if name == "ndfeb_n42" else None
        return cls((H, B), mu_rec, H_min=end, straight=not name.startswith("alnico"), name=name)

    def _major(self, H):
        """J and dJ/dH on the major curve; below its first point its slope there (iterates only: such results are refused),
        above H = 0 its slope at 0 (Alnico 5: none, J = B_r; the straight lines go on)."""
        a, b = self._ends
        x = np.clip(H, self._H[0], 0.0)
        if self.straight:
            k = np.clip(np.searchsorted(self._H, x, side="right") - 1, 0, len(self._s) - 1)
            j, d = self._J[k] + self._s[k] * (x - self._H[k]), self._s[k]
        else:
            j, d = self._p(x), self._d(x)
        return (j + np.where(H < x, a, b) * (H - x), np.where(H < x, a, np.where(H > x, b, d)))

    def _law(self, H, low):
        """J(H; low) and its slope; ``low``: the lowest field met before (H itself below it)."""
        j, d = self._major(H)
        line = self._major(np.minimum(low, H))[0] + self.chi * MU0 * (H - low)
        rec = (H > low) & (line < j)
        return np.where(rec, line, j), np.where(rec, self.chi * MU0, d)

    def J(self, H, low=0.0):
        """The polarisation J (T) at the field H (A/m) of a cell whose lowest field so far is ``low`` (0: fresh from
        saturation). Refuses H or ``low`` below ``H_min``."""
        H, low = np.asarray(H, float), np.minimum(np.asarray(low, float), 0.0)
        least = np.min(np.minimum(H, low), initial=0.0)
        if not least >= self.H_min:
            raise _off_curve(self, least)
        j = self._law(H, low)[0]
        return j if j.ndim else float(j)

    def B(self, H, low=0.0):
        """B = µ₀H + J(H; low) (T)."""
        return MU0 * np.asarray(H, float) + self.J(H, low)

    def as_dict(self) -> dict:
        H, B = (None, None) if self.curve is None else (v.tolist() for v in self.curve)
        return {"curve": self.Br if H is None else [H, B], "mu_rec": self.mu_rec, "straight": self.straight,
                "H_min": self.H_min if self.H_min > -math.inf else None, "name": self.name}      # None: a line without an end

    def __eq__(self, other):
        return isinstance(other, MagnetMaterial) and self.as_dict() == other.as_dict()

    __hash__ = None


def _off_curve(material, H):
    return coded(ValueError(T("a permanent magnet: the field {H:.4g} A/m against the magnetisation lies beyond the end "
                              "{H_min:.4g} A/m of the material's demagnetisation curve", H=float(H),
                              H_min=float(material.H_min))), "permanent_magnet.off_curve")


# ======================================================================================================================
# the corners' sums
# ======================================================================================================================

def _offsets(p, edges):
    """The places p (M, 3) relative to the corners' coordinates: u (M, nx + 1, 1, 1), v (M, 1, ny + 1, 1), w (…, nz + 1).
    On a plane of charges the value is the one above it (z rising), on the lowest plane the one below: the outside of both
    pole faces, and the cell above on an interface (``_cell``)."""
    u = (p[:, 0, None] - edges[0])[:, :, None, None]
    v = (p[:, 1, None] - edges[1])[:, None, :, None]
    w = p[:, 2, None] - edges[2]
    w = np.where(w == 0, np.where(np.arange(w.shape[1]) == 0, -1e-300, 1e-300), w)[:, None, None, :]
    return u, v, w


def _along(u, v, w, R):
    """The corner's term of H along the magnetisation."""
    return np.arctan(u * v / (w * R))


def _across(u, v, w, R):
    """−ln(v + R): the corner's term of H along x (u and v exchanged: along y) but for ln(u² + w²) where v < 0, which is
    given apart (M, nx + 1, 1, nz + 1): written so, nothing cancels beside the line of an edge."""
    return -np.where(v < 0, -1.0, 1.0) * np.log(R + np.abs(v)), -np.log(np.maximum(u * u + w * w, _LINE ** 2))


# ======================================================================================================================
# the bar
# ======================================================================================================================

def _graded(n, g):
    """n + 1 edges from −1 to 1, closer together towards both ends by g (0 … 1), odd to the bit: mirror images meet."""
    t = np.linspace(-1.0, 1.0, n + 1)
    e = np.sin(0.5 * math.pi * g * t) / math.sin(0.5 * math.pi * g) if g else t
    return 0.5 * (e - e[::-1])


def _default_cells(size):
    x, y = size[0], size[1]
    n = [max(4, 2 * math.ceil(4 * v / max(x, y) - 1e-9)) for v in (x, y)]
    return n[0], n[1], 48


class BarMagnet(mf.Source):
    """A bar of the full ``size`` (x, y, length) in m, magnetised along its length, of a ``MagnetMaterial``; its centre at
    ``centre``, its north pole towards ``axis``, its own x towards ``side``.

    ``cells`` (nx, ny, nz): by default 8 across the wider side, in proportion (at least 4) across the other, 48 along,
    thinner towards the faces by ``grade``, across and along (0: even; 0.95: the end cells of a 60 mm bar are 0.2 mm
    thick). (6, 12, 72) for the school's AlNiCo bar halves the errors at eight times the time (the module's text). Its
    state, arrays (nx, ny, nz): ``J`` (T), ``H`` (A/m, along ``axis``) and ``low``, the lowest H each cell has met: None for J
    and H until ``equilibrate``. A bar does not change: ``equilibrate``, ``at`` and ``fresh`` give new ones."""

    solid = True

    def __init__(self, size, material: MagnetMaterial, centre=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0), *, side=None,
                 cells=None, grade=(0.9, 0.95)):
        self._shell = mf.Magnet(mf.Cuboid(size, 1.0), centre, axis, side=side)
        if not isinstance(material, MagnetMaterial):
            raise _bad(T("a bar magnet needs a MagnetMaterial"))
        self.material = material
        self.size, self.centre, self.axis = self._shell.body.size, self._shell.centre, self._shell.axis
        self.side, self._F, self._size = self._shell.side, self._shell._F, self._shell._size
        n = mf._numbers(_default_cells(self.size) if cells is None else cells)
        g = mf._numbers(grade)
        if n.shape != (3,) or np.any(n != np.round(n)) or np.any(n < 1) or not np.prod(n) <= 20000 or g.shape != (2,) \
                or not np.all((g >= 0) & (g < 1)):
            raise _bad(T("a bar magnet: cells are three whole numbers above 0, 20 000 cells at most, and the grading is two "
                         "numbers from 0 to below 1"))
        self.grade = tuple(g.tolist())
        self.cells = tuple(int(v) for v in n)
        self._edges = tuple(0.5 * L * _graded(k, v) for L, k, v in zip(self.size, self.cells, (g[0], g[0], g[1])))
        self.J = self.H = None
        self.low = np.zeros(self.cells)
        self.low.setflags(write=False)

    # ------------------------------------------------------------------------------------------------- copies

    def _copy(self, **state):
        new = object.__new__(BarMagnet)
        new.__dict__.update({k: v for k, v in self.__dict__.items() if not k.startswith("_c_")})
        for k, v in state.items():
            v = np.array(v, float)
            v.setflags(write=False)
            setattr(new, k, v)
        return new

    def at(self, centre, axis=None, side=None) -> "BarMagnet":
        """The same bar in the same state at another place (``axis``, ``side`` None: turned as before)."""
        new = self._copy()
        turned = axis is not None or side is not None
        new._shell = mf.Magnet(mf.Cuboid(self.size, 1.0), centre, self.axis if axis is None else axis,
                               side=side if turned else self._F[0])
        new.centre, new.axis, new.side, new._F = new._shell.centre, new._shell.axis, new._shell.side, new._shell._F
        return new

    def fresh(self) -> "BarMagnet":
        """The same bar magnetised again to saturation in a closed circuit: its history forgotten, no state yet."""
        new = self._copy(low=np.zeros(self.cells))
        new.J = new.H = None
        return new

    # ------------------------------------------------------------------------------------------------- the cells

    @property
    def u(self):
        """The unit vector of the magnetisation."""
        return self._F[2]

    @property
    def volumes(self):
        """The cells' volumes (nx, ny, nz), m³."""
        dx, dy, dz = (np.diff(e) for e in self._edges)
        return dx[:, None, None] * dy[:, None] * dz

    def _own_centres(self):
        x = [0.5 * (e[1:] + e[:-1]) for e in self._edges]
        return np.stack(np.meshgrid(*x, indexing="ij"), -1).reshape(-1, 3)

    @property
    def places(self):
        """The cells' centres in the laboratory (nx, ny, nz, 3), m."""
        return (self.centre + self._own_centres() @ self._F).reshape(*self.cells, 3)

    def _state(self):
        if self.J is None:
            raise coded(ValueError(T("a permanent magnet: the bar is still in its magnetiser; equilibrate takes it out")),
                        "permanent_magnet.not_settled")
        return self.J

    @property
    def moment(self):
        """The magnetic moment (3 numbers, A·m²)."""
        return float(np.sum(self._state() * self.volumes)) / MU0 * self.u

    @property
    def mean_J(self) -> float:
        """The polarisation's mean over the volume (T)."""
        return float(np.sum(self._state() * self.volumes)) / float(np.prod(self.size))

    def _sigma(self):
        """The charge densities (T) of the nz + 1 planes across the axis (nx, ny, nz + 1)."""
        J = self._state()
        z = np.zeros((*self.cells[:2], 1))
        return np.concatenate([z, J], 2) - np.concatenate([J, z], 2)

    # ------------------------------------------------------------------------------------------------- its field

    def _weights(self):
        """The corners' weights (nx + 1, ny + 1, nz + 1), and their sums over the corners from j on along x, along y."""
        if not hasattr(self, "_c_w"):
            s = np.pad(self._sigma(), ((1, 1), (1, 1), (0, 0)))
            c = s[:-1, :-1] - s[1:, :-1] - s[:-1, 1:] + s[1:, 1:]
            beyond = [np.pad(np.flip(np.cumsum(np.flip(c, a), a), a), [(0, int(k == a)) for k in range(3)]) for a in (0, 1)]
            self._c_w = c, *beyond
        return self._c_w

    def _far_nodes(self):
        """How many nodes the far sum needs along each side: seen from the border, _FAR of the largest side away, the
        kernel's nearest singularity lies 2·_FAR·(largest/this side) half-sides off the side, in the complex plane; the
        interpolation's error falls as ρⁿ with ln ρ = arsinh of that. 16 nodes on the largest side (10⁻⁸ of B) and as
        many on the others as give the same."""
        largest = np.max(self.size)
        n = 16 * math.asinh(2 * _FAR) / np.arcsinh(2 * _FAR * largest / self.size)
        return tuple(max(6, math.ceil(v - 1e-9)) for v in n)

    def _far_charges(self):
        """Point charges (places, T·m²) whose field is the bar's from the border on (``_H_own``): the kernel
        interpolated by Chebyshev polynomials over the bar's box, the polynomials integrated over the charged planes."""
        if not hasattr(self, "_c_far"):
            n = self._far_nodes()
            t = [np.cos((2 * np.arange(k) + 1) * math.pi / (2 * k)) for k in n]
            node = [0.5 * L * x for L, x in zip(self.size, t)]

            def basis(k, x):                               # the k Lagrange polynomials of the Chebyshev nodes at x in (-1, 1)
                q = np.arange(1, k)
                a = np.arccos(np.clip(x, -1, 1))[..., None]
                return (1 + 2 * np.sum(np.cos(q * a)[..., None, :] * np.cos(q * np.arccos(t_of[k])[:, None]), -1)) / k
            t_of = dict(zip(n, t))
            L = []
            for k, e, size in zip(n[:2], self._edges, self.size):
                g, wg = mf._unit((k + 1) // 2)                 # exact for the polynomials of the order k − 1
                d = np.diff(e)
                x = (e[:-1, None] + d[:, None] * g) / (0.5 * size)
                L.append(np.einsum("cgk,g,c->ck", basis(k, x), wg, d))
            L.append(basis(n[2], self._edges[2] / (0.5 * self.size[2])))
            q = np.einsum("ijp,ia,jb,pc->abc", self._sigma(), *L)
            self._c_far = np.stack(np.meshgrid(*node, indexing="ij"), -1).reshape(-1, 3), q.ravel()
        return self._c_far

    def _H_own(self, p):
        """H (A/m, the bar's own frame) at the places p (N, 3) of that frame."""
        out = np.empty(p.shape)
        gap = np.linalg.norm(np.maximum(np.abs(p) - 0.5 * self.size, 0.0), axis=1)
        far = gap > _FAR * np.max(self.size)
        i = np.nonzero(far)[0]
        if len(i):
            X, q = self._far_charges()
            x2 = np.sum(X * X, 1)
            for k in range(0, len(i), 100):
                r = p[i[k:k + 100]]
                s = np.sum(r * r, 1)[:, None] + x2 - 2.0 * (r @ X.T)
                g = q / (s * np.sqrt(s))
                out[i[k:k + 100]] = r * np.sum(g, 1)[:, None] - g @ X
        i = np.nonzero(~far)[0]
        if len(i):
            c, cx, cy = self._weights()
            flat, size = c.ravel(), max(1, 60000 // c.size)
            for k in range(0, len(i), size):
                q = p[i[k:k + size]]
                m = len(q)
                u, v, w = _offsets(q, self._edges)
                R = np.sqrt(u * u + v * v + w * w)
                out[i[k:k + size], 2] = _along(u, v, w, R).reshape(m, -1) @ flat
                near, line = _across(u, v, w, R)
                j = np.searchsorted(self._edges[1], q[:, 1], side="right")
                hx = near.reshape(m, -1) @ flat + np.einsum("mik,imk->m", line[:, :, 0, :], cy[:, j, :])
                near, line = _across(v, u, w, R)
                j = np.searchsorted(self._edges[0], q[:, 0], side="right")
                hy = near.reshape(m, -1) @ flat + np.einsum("mjk,mjk->m", line[:, 0, :, :], cx[j, :, :])
                out[i[k:k + size], 0], out[i[k:k + size], 1] = hx, hy
        return _FIELD * out

    def _cell(self, p):
        """The index of the cell that holds each place p of the bar's own frame (the upper one on an interface)."""
        return tuple(np.clip(np.searchsorted(e, p[:, a], side="right") - 1, 0, self.cells[a] - 1)
                     for a, e in enumerate(self._edges))

    def _eval(self, Q):
        J = self._state()
        p = self._shell._own(Q)
        b = MU0 * self._H_own(p)
        q = np.abs(p) - 0.5 * self.size
        tiny = mf._TINY * self._size
        m = np.nonzero(np.max(q, axis=1) < 0)[0]
        if len(m):
            b[m, 2] += J[self._cell(p[m])]
        side = np.maximum(q[:, 0], q[:, 1])
        return b @ self._F, (np.abs(side) < tiny) & (q[:, 2] < tiny)

    def H_at(self, X, singular: str = "refuse"):
        """H (A/m) of the bar's own charges at X (..., 3), inside too; without the outer sources' (compare ``H``, the
        cells' whole field along the axis)."""
        B = self.B(X, singular)
        Q, shape = mf._points(X)
        p = self._shell._own(Q)
        J = np.where(np.max(np.abs(p) - 0.5 * self.size, axis=1) < 0, self._state()[self._cell(p)], 0.0)
        return (B - (J[:, None] * self.u).reshape(shape)) / MU0

    def _refusal(self, x):
        return self._shell._refusal(x)

    def _inside(self, Q):
        return self._shell._inside(Q)

    def _skin(self, Q):
        return self._shell._skin(Q)

    # ------------------------------------------------------------------------------------------------- stored

    def as_dict(self) -> dict:
        """The bar with its state as strings, numbers and lists; ``source`` gives it back to the bit."""
        state = {k: None if (v := getattr(self, k)) is None else v.tolist() for k in ("J", "H", "low")}
        return {"kind": "bar_magnet", "size": self.size.tolist(), "material": self.material.as_dict(),
                "centre": self.centre.tolist(), "axis": self.axis.tolist(),
                "side": None if self.side is None else self.side.tolist(), "cells": list(self.cells),
                "grade": list(self.grade), **state}


def source(d: dict) -> mf.Source:
    """The source that ``as_dict()`` described: a bar magnet, a ``Field`` that holds some, or any source of
    ``core.em.magnetic_field`` (its own ``source`` knows no bar magnets). A description with a field missing, unknown or of
    the wrong kind is refused (``permanent_magnet.bad_input``)."""
    kind = d.get("kind") if isinstance(d, dict) else None
    if kind == "field" and set(d) == {"kind", "sources"} and isinstance(d["sources"], (list, tuple)):
        return mf.Field([source(s) for s in d["sources"]])
    if kind not in ("field", "bar_magnet"):
        return mf.source(d)
    m = d.get("material")
    if kind == "field" or set(d) != _STORED or not isinstance(m, dict) or set(m) != _STORED_MATERIAL:
        raise _stored()
    m = dict(m, H_min=-math.inf if m["H_min"] is None else m["H_min"])
    bar = BarMagnet(d["size"], MagnetMaterial(m.pop("curve"), m.pop("mu_rec"), **m), d["centre"], d["axis"], side=d["side"],
                    cells=d["cells"], grade=d["grade"])
    state = {k: mf._numbers(d[k]) for k in ("J", "H", "low") if d[k] is not None or k == "low"}
    if any(v.shape != bar.cells or not np.all(np.isfinite(v)) for v in state.values()) or np.any(state["low"] > 0) \
            or ("J" in state) != ("H" in state):
        raise _stored()
    return bar._copy(**state)


_STORED = {"kind", "size", "material", "centre", "axis", "side", "cells", "grade", "J", "H", "low"}
_STORED_MATERIAL = {"curve", "mu_rec", "straight", "H_min", "name"}


def _stored():
    return _bad(T("a permanent magnet: the description of a stored bar has a field that is missing, unknown or not what it "
                  "should be"))


# ======================================================================================================================
# the equilibrium
# ======================================================================================================================

def _bars(bars):
    out = list(bars) if isinstance(bars, (list, tuple)) else [bars]
    if not out or not all(isinstance(b, BarMagnet) for b in out):
        raise _bad(T("a permanent magnet: one or more BarMagnets are needed"))
    return out


def _overlap(a: BarMagnet, b: BarMagnet) -> bool:
    """Whether two bars share a volume (separating axes; a touch, to 10⁻⁶ of the size, is not an overlap)."""
    d = b.centre - a.centre
    axes = [*a._F, *b._F] + [np.cross(e, f) for e in a._F for f in b._F]
    for n in axes:
        s = np.linalg.norm(n)
        if s > 1e-9:
            n = n / s
            reach = 0.5 * (np.abs(a._F @ n) @ a.size + np.abs(b._F @ n) @ b.size)
            if abs(d @ n) >= reach - 1e-6 * (a._size + b._size):
                return False
    return True


def _apart(bars):
    for i, a in enumerate(bars):
        for b in bars[i + 1:]:
            if _overlap(a, b):
                raise mf._overlap(0.5 * (a.centre + b.centre))


def _clear(bars, field, X):
    """Refuses a source of ``field`` that shares space with a bar (``magnetics.inside_magnet``): by its shape where it is a
    magnet, a wire, a winding or a dipole of ``core.em.magnetic_field`` or another bar, else by the places X inside the
    bars."""
    for s in mf._flat(field):
        for b in bars:
            if isinstance(s, BarMagnet):
                _apart([b, s])
            elif (x := mf._meet(b._shell, s)) is not None:
                raise mf._overlap(x)
        hit = s.inside(X) if hasattr(s, "inside") else np.zeros(len(X), bool)
        if hit.any():
            raise mf._overlap(X[hit][0])


def _outer(H_ext, bars, X):
    """The outer field (A/m) at the bars' cells X (n, 3) from what ``equilibrate`` admits: 0, a vector, a source."""
    if callable(getattr(H_ext, "B", None)):
        _clear(bars, H_ext, X)
        return H_ext.B(X) / MU0
    v = mf._numbers(0.0 if H_ext is None else H_ext)
    if v.shape == () and v == 0:
        v = np.zeros(3)
    if v.shape != (3,) or not np.all(np.isfinite(v)):
        raise _bad(T("a permanent magnet: the outer field is 0, three numbers (A/m) or a source with a method B"))
    return np.broadcast_to(v, X.shape)


def _mirrors(bars, start, h):
    """The permutations of all the cells by the mirror planes of the set (its charges to themselves or to their
    opposites, the histories and the outer field ``h`` to themselves)."""
    F0 = bars[0]._F
    signs = []
    for b in bars:
        s = b._F @ F0.T
        if np.max(np.abs(np.abs(s) - np.eye(3))) > 1e-12:
            return []
        signs.append(np.sign(np.diag(s)))
    tol = 1e-9 * max(b._size for b in bars)
    mid = np.mean([b.centre for b in bars], axis=0)
    low = np.concatenate([b.low.ravel() for b in bars])
    out = []
    for a in range(3):
        perm, poles = np.empty(start[-1], int), set()
        for i, b in enumerate(bars):
            image = b.centre - 2 * ((b.centre - mid) @ F0[a]) * F0[a]
            for j, c in enumerate(bars):
                if np.max(np.abs(c.centre - image)) < tol and np.max(np.abs(c.size - b.size)) < tol \
                        and c.cells == b.cells and c.grade == b.grade and c.material == b.material:
                    break
            else:
                break
            flip = signs[i] * signs[j] * np.where(np.arange(3) == a, -1.0, 1.0)
            poles.add(flip[2])                                 # the axis's sense in the image: the sign of its charges
            idx = np.arange(start[j], start[j + 1]).reshape(c.cells)
            perm[start[i]:start[i + 1]] = np.flip(idx, [q for q in range(3) if flip[q] < 0]).ravel()
        else:
            if len(poles) == 1 and np.array_equal(low, low[perm]) \
                    and np.max(np.abs(h - h[perm])) <= 1e-9 * np.max(np.abs(h)):
                out.append(perm)
    return out


def _action(bar, P, u):
    """The field along the unit vectors u (n, 3) at the places P (n, 3) of each cell of ``bar`` with J = 1 T: (n, cells)."""
    out = np.empty((len(P), int(np.prod(bar.cells))))
    p, e = bar._shell._own(P), u @ bar._F.T
    straight = np.max(np.abs(e[:, :2])) < 1e-12
    size = max(1, 100000 // int(np.prod([n + 1 for n in bar.cells])))
    for k in range(0, len(P), size):
        s = slice(k, k + size)
        U, V, W = _offsets(p[s], bar._edges)
        R = np.sqrt(U * U + V * V + W * W)
        g = e[s, 2, None, None, None] * _along(U, V, W, R)
        if not straight:
            near, line = _across(U, V, W, R)
            g = g + e[s, 0, None, None, None] * (near + np.where(V < 0, line, 0.0))
            near, line = _across(V, U, W, R)
            g = g + e[s, 1, None, None, None] * (near + np.where(U < 0, line, 0.0))
        for a in (1, 2, 3):
            g = np.diff(g, axis=a)
        out[s] = g.reshape(len(g), -1)
    return _FIELD * out


def equilibrate(bars, H_ext=0.0, history: bool = True, *, rtol: float = 1e-12, max_steps: int = 200) -> list[BarMagnet]:
    """The bars in the state they take together: in every cell H = the axial field of all the charges + ``H_ext``, J = J(H;
    the lowest field met, this one included). Returns new bars in the order given; ``bars`` may be one bar.

    ``H_ext``: the outer field: 0, three numbers (A/m, uniform) or a source of ``core.em.magnetic_field`` (a coil, a rigid
    magnet, the Earth's field). ``history`` False: a cell goes back up the curve itself, as if nothing were ever lost (*not*
    what a magnet does: the comparison), and the bars' memories stay as they were.

    The result holds the equations to ``rtol`` of B_r/µ₀. Refused: bars that overlap one another or a magnet, a wire or a
    winding of ``H_ext`` (``magnetics.inside_magnet``; a touch is no overlap), a field beyond the material's curve
    (``permanent_magnet.off_curve``), no convergence in ``max_steps`` (``permanent_magnet.no_convergence``)."""
    bars = _bars(bars)
    _apart(bars)
    if not 1e-14 <= mf._number(T("the relative tolerance"), rtol) < 1e-3:
        raise _bad(T("a permanent magnet: the relative tolerance must lie between 1e-14 and 1e-3"))
    start = np.cumsum([0] + [b.J.size if b.J is not None else int(np.prod(b.cells)) for b in bars])
    places = np.concatenate([b.places.reshape(-1, 3) for b in bars])
    axes = np.concatenate([np.broadcast_to(b.u, (n, 3)) for b, n in zip(bars, np.diff(start))])
    outer = np.einsum("nc,nc->n", _outer(H_ext, bars, places), axes)

    # one cell of every group of mirror images
    group = np.arange(start[-1])
    mirrors = _mirrors(bars, start, outer)
    for _ in range(len(mirrors)):
        for perm in mirrors:
            group = np.minimum(group, group[perm])
    rep, of = np.unique(group, return_inverse=True)
    n = len(rep)
    N = np.zeros((n, n))
    for b, i, j in zip(bars, start[:-1], start[1:]):
        fold = sparse.csr_matrix((np.ones(j - i), (of[i:j], np.arange(j - i))), shape=(n, j - i))
        N += (fold @ _action(b, places[rep], axes[rep]).T).T
    outer = outer[rep]
    low = np.concatenate([b.low.ravel() for b in bars])[rep] if history else np.zeros(n)
    which = np.searchsorted(start, rep, side="right") - 1

    def law(H):
        j, d = np.empty(n), np.empty(n)
        for i, b in enumerate(bars):
            m = which == i
            if m.any():
                j[m], d[m] = b.material._law(H[m], np.minimum(low[m], H[m]))
        return j, d

    def one(i, h):
        return bars[which[i]].material._law(h, np.minimum(low[i], h))[0]

    unit = max(b.material.Br for b in bars) / MU0
    H = np.concatenate([(b.low if b.H is None else b.H).ravel() for b in bars])[rep] * 1.0
    if not any(b.H is not None for b in bars):                 # out of the magnetiser: begin inside the curves
        H = np.array([-0.5 * min(-bars[i].material.H_min, 0.5 * unit) for i in which])
    J, d = law(H)
    r = H - N @ J - outer
    e = np.linalg.norm(r)
    eye = np.eye(n)
    good, stuck = rtol * unit, 0
    for _ in range(max_steps):
        if np.max(np.abs(r)) <= good:
            break
        step = np.linalg.solve(eye - N * d, -r)
        t = 1.0
        while True:                                            # shorten the step until the residual falls
            H1 = H + t * step
            J1, d1 = law(H1)
            r1 = H1 - N @ J1 - outer
            e1 = np.linalg.norm(r1)
            if e1 < (1 - 0.1 * t) * e or t < 1e-2:
                break
            t *= 0.5
        if not e1 < e:                                         # a kink: one cell after another
            stuck += 1
            H1 = _sweep(N, outer, one, H, J)
            J1, d1 = law(H1)
            r1 = H1 - N @ J1 - outer
            e1 = np.linalg.norm(r1)
        H, J, d, r, e = H1, J1, d1, r1, e1
    else:
        raise coded(RuntimeError(T("a permanent magnet: no equilibrium was found (the largest error left is {error:.3g} A/m)",
                                   error=float(np.max(np.abs(r))))), "permanent_magnet.no_convergence")
    least = np.array([b.material.H_min for b in bars])[which]
    if np.any(H < least):
        i = int(np.argmin(H - least))
        raise _off_curve(bars[which[i]].material, H[i])
    H, J = H[of], J[of]
    out = []
    for b, i, j in zip(bars, start[:-1], start[1:]):
        h = H[i:j].reshape(b.cells)
        out.append(b._copy(J=J[i:j].reshape(b.cells), H=h, low=np.minimum(b.low, h) if history else b.low))
    return out


def _sweep(N, outer, one, H, J, times=2):
    """``times`` nonlinear Gauss–Seidel sweeps: every cell's own equation h − N_ii J(h) = the others' field, in turn; its
    left side rises with h (N_ii < 0), so its one root lies between bounds that J ≤ 2B_r gives; found by nested
    grids and a chord. ``one(i, h)``: J of the cell i at the fields h."""
    H, J = H.copy(), J.copy()
    for _ in range(times):
        for i in range(len(H)):
            k, rest = N[i, i], N[i] @ J - N[i, i] * J[i] + outer[i]
            hi = rest + abs(k) * 1e-3
            lo = rest - abs(k) * 3.0
            for _ in range(5):
                h = np.linspace(lo, hi, 60)
                f = h - k * one(i, h) - rest
                q = min(max(int(np.searchsorted(f, 0.0)), 1), 59)
                lo, hi, f0, f1 = h[q - 1], h[q], f[q - 1], f[q]
            H[i] = lo - f0 * (hi - lo) / (f1 - f0) if f1 > f0 else lo
            J[i] = one(i, np.array([H[i]]))[0]
    return H


# ======================================================================================================================
# the force
# ======================================================================================================================

_ORDERS = ((2, 1), (3, 2), (5, 3), (8, 4), (12, 6))      # Gauss nodes a side of a cell on the pole faces, on the planes within


def _charges(bar, face, inner):
    """Places (own frame) and charges (T·m²) of Gauss's rule over the bar's charged planes."""
    s = bar._sigma()
    P, Q = [], []
    for m, planes in ((face, [0, bar.cells[2]]), (inner, list(range(1, bar.cells[2])))):
        g, w = mf._unit(m)
        x, y = ((e[:-1, None] + np.diff(e)[:, None] * g).ravel() for e in bar._edges[:2])
        wx, wy = ((np.diff(e)[:, None] * w).ravel() for e in bar._edges[:2])
        q = np.repeat(np.repeat(s[:, :, planes], m, 0), m, 1) * wx[:, None, None] * wy[:, None]
        P.append(np.stack(np.meshgrid(x, y, bar._edges[2][planes], indexing="ij"), -1).reshape(-1, 3))
        Q.append(q.ravel())
    return np.concatenate(P), np.concatenate(Q)


def load(bar: BarMagnet, field, about=None, rtol: float = 1e-4) -> mf.Load:
    """The force (N) on ``bar`` in ``field`` (without the bar's own: other bars, a coil, a sum of sources) and its torque
    (N·m) about ``about`` (None: the bar's centre) as ``core.em.magnetic_field.Load``: Σ q B over the magnetic charges of
    the bar's planes by Gauss's rule on every cell's rectangle, its order raised until F changes by less than ``rtol`` of
    Σ|q B| (``error``: the last change, N; its order ends at 12 × 12 nodes on a pole face's cell, so look at ``error`` for a
    bar of few cells that touches another). The bar's state is taken as it is: ``equilibrate`` it in the same field first.
    Refuses a bar that overlaps a source (``magnetics.inside_magnet``)."""
    return _gauss(bar, field, about, rtol)[0]


def _gauss(bar, field, about, rtol):
    """``load`` and the sum Σ|q B| (N) of its last order."""
    bar, = _bars([bar])
    mf._is_field(field)
    mf._tolerance(rtol)
    about = mf._about(about, bar.centre)
    bar._state()
    last, error = None, math.inf
    for order in _ORDERS:
        x, q = _charges(bar, *order)
        X = bar.centre + x @ bar._F
        if last is None:
            _clear([bar], field, X[np.max(np.abs(x) - 0.5 * bar.size, axis=1) < -1e-6 * bar._size])
        f = q[:, None] / MU0 * mf._beside(field, X)
        F, torque, size = np.sum(f, 0), np.sum(np.cross(X - about, f), 0), float(np.sum(np.linalg.norm(f, axis=1)))
        if last is not None:
            error = float(np.linalg.norm(F - last))
            if error <= rtol * size:
                break
        last = F
    return mf.Load(F, torque, error), size


def pull(bar: BarMagnet, field) -> np.ndarray:
    """The force (3 numbers, N) on ``bar`` in ``field`` (without the bar's own: another bar, a coil, a sum of sources). Bars
    whose magnetic axes are parallel (or opposite) to its own and whose sides are parallel too act on it in closed form
    (every charged rectangle on every other: no quadrature); for other sources, bars at a right angle among them, it is the
    F of ``load`` to 10⁻⁵ of Σ|q B|. Where that rule does not settle to 10⁻³ (bars askew that touch: its error is then per
    cents) it is refused (``permanent_magnet.no_convergence``): leave a gap, or ask ``load``, which tells its error. The
    states are taken as they are: ``equilibrate`` the set first."""
    bar, = _bars([bar])
    mf._is_field(field)
    bar._state()
    F, rest = np.zeros(3), []
    for s in mf._flat(field):
        if isinstance(s, BarMagnet):
            _apart([bar, s])
            turn = np.round(s._F @ bar._F.T)
            if abs(turn[2, 2]) == 1 and np.max(np.abs(turn @ bar._F - s._F)) < 1e-12:
                F = F + _sheets_on_sheets(bar, s, turn)
                continue
        rest.append(s)
    if not rest:
        return F
    L, size = _gauss(bar, mf.Field(rest), None, 1e-5)
    if L.error > 1e-3 * size:
        raise coded(RuntimeError(T("a permanent magnet: the force did not settle (its last change is {error:.3g} N); leave a "
                                   "gap between the bodies or take load, which gives its error", error=L.error)),
                    "permanent_magnet.no_convergence")
    return F + L.F


def _same(d, size):
    """The values of d that differ by more than 10⁻⁹ of ``size``, rising, and the index of each d's own."""
    key, back = np.unique(np.round(d / (1e-9 * size)), return_inverse=True)
    return np.bincount(back, d) / np.bincount(back), back


def _sheets_on_sheets(b2, b1, turn):
    """The force on b2 from b1, their edges parallel (``turn``: b2's own coordinates → b1's, a signed permutation): with u,
    v, w from a corner of b1 to one of b2 and c₁, c₂ the corners' weights, F = (1/4πµ₀) Σ c₁c₂ ∇Ψ,

        Ψ = ½u(v² − w²) ln(r − u) + ½v(u² − w²) ln(r − v) + uvw arctan(uv/rw) + r(u² + v² − 2w²)/6

    (−Ψ is 1/r integrated twice over u and twice over v). Terms linear in u or in v leave the sum, so ln(r − u) stands as
    −asinh(u/√(v² + w²)). ∂Ψ/∂u is odd in u and even in v, ∂Ψ/∂v the other way round, ∂Ψ/∂w even in both: pairs of corners
    with the same |u|, |v| and w are taken once, with their weights' sums. Two touching pole faces: the limit from a gap."""
    shift = b1._F @ (b2.centre - b1.centre)
    c1, c2 = b1._weights()[0], b2._weights()[0]
    along = [int(np.argmax(np.abs(turn[a]))) for a in range(3)]             # b2's axis along b1's x, y, z
    sense = [turn[a, along[a]] for a in range(3)]
    c2 = np.transpose(c2, along)
    n2, n1 = c2.shape[2], c1.shape[2]
    sides = []
    for a in (0, 1):
        d = (shift[a] + sense[a] * b2._edges[along[a]][:, None] - b1._edges[a]).ravel()
        value, back = _same(np.abs(d), b1.size[a])
        pairs = [np.nonzero(back == k)[0] for k in range(len(value))]
        sides.append((value, [(*np.divmod(i, len(b1._edges[a])), np.where(d[i] < 0, -1.0, 1.0)) for i in pairs]))
    (us, pu), (vs, pv) = sides
    w, back = _same((shift[2] + sense[2] * b2._edges[2][:, None] - b1._edges[2]).ravel(), b1.size[2])
    w = np.where(np.abs(w) < 1e-12 * b1._size, 1e-200 if shift[2] >= 0 else -1e-200, w)
    order = np.argsort(back, kind="stable")
    first = np.searchsorted(back[order], np.arange(len(w)))
    W = np.empty((3, len(us), len(vs), len(w)))                             # the weights for ∂/∂u, ∂/∂v, ∂/∂w
    for i, (i2, i1, su) in enumerate(pu):
        for j, (j2, j1, sv) in enumerate(pv):
            x, y = c2[i2[:, None], j2].reshape(-1, n2), c1[i1[:, None], j1].reshape(-1, n1)
            for k, sign in enumerate((np.repeat(su, len(sv)), np.tile(sv, len(su)), None)):
                g = ((x if sign is None else x * sign[:, None]).T @ y).ravel()
                W[k, i, j] = np.add.reduceat(g[order], first)
    needed = np.max(np.abs(W), axis=(1, 2, 3)) > 1e-13 * np.max(np.abs(W))
    F = np.zeros(3)
    v, w = vs[:, None], w[None, :]
    for i, u in enumerate(us):
        r = np.sqrt(u * u + v * v + w * w)
        a, b = v * v + w * w, u * u + w * w                                 # 0: the corners lie on one line of edges, and
        with np.errstate(divide="ignore", invalid="ignore"):               # what multiplies that logarithm is 0 as well
            lu = np.where(a > 0, np.log(r + u) - 0.5 * np.log(a), 0.0)
            lv = np.where(b > 0, np.log(r + v) - 0.5 * np.log(b), 0.0)
        t = np.sign(w) * np.arctan2(u * v, r * np.abs(w))
        f = (0.5 * (w * w - v * v) * lu - u * v * lv + v * w * t + 0.5 * r * u,
             0.5 * (w * w - u * u) * lv - u * v * lu + u * w * t + 0.5 * r * v,
             u * w * lu + v * w * lv + u * v * t - r * w)
        for k in range(3):
            if needed[k]:
                F[k] += np.sum(W[k, i] * f[k])
    return _FIELD * sense[0] * sense[1] * (F @ b1._F)
