# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The light-second circuit's computations for ``r14_long_circuit`` (EX3 electricity design
``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §5, as corrected by the engine steps E-W, E-F, E-T).

Three set-ups, each by the engine's own modules (this file only arranges them):

* ``history``: the whole history of the lamp's current, 1 ns to 10⁴ s, on a logarithmic grid of times, by
  ``lfphys.theories.approx.thin_wires`` (the antenna and the line modes of two parallel thin wires: infinite wires by
  the spectral solution up to 2L/c = 1 s, the finite light-second loop by the method of moments after it; the
  hand-over computed both ways at 0.5 and 1 s), beside the line theory (``theories.approx.tline``: the same loop as two lines
  shorted at their far ends; lossless lines by the circuit solver with the lamp's filament as its own element,
  ``theories.models.circuit_devices``) and Kirchhoff's lumped laws (``theories.approx.circuits``: the loop's resistance
  and inductance in series with the load).
* ``field``: the first 53 ns by Maxwell's equations on a grid (``core.em.fdtd`` with the thin wires and lumped elements
  of step E-F): the Poynting vector in the plane of the wires, the wires' currents along them, the lamp's voltage; beside
  it the thin-wire solution of the same bench (lossless, the grid's gap) and of real copper.
* ``lenz``: Lenz's miniature (arXiv:2501.03896: two 10 m coaxial cables of 50 Ω, 2.5 V, a 150 Ω or 30 Ω load) by the
  line theory in the circuit solver, beside the paper's own recursion (its Appendix C) and its measured levels.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.data import COPPER_IACS
from lfphys.core.em import fdtd as F
from lfphys.theories.approx import circuits as K
from lfphys.theories.approx import thin_wires as TW
from lfphys.theories.approx import tline as TL
from lfphys.theories.models import circuit_devices as CD

C0 = TW.C0
ETA0 = TW.ETA0
#: each side's line: half a light-second, so that a wave's round trip takes exactly 1 s
HALF_LIGHT_SECOND = C0 / 2.0
#: the lamp of the bench (E-D: a 12 V 5 W filament at 2700 K; its cold resistance follows)
LAMP = "lamp_12v_5w"
#: the gaps' width in the thin-wire model (E-W: a Gaussian of the rms width of a uniform 5 cm gap)
GAP = 0.05
#: the history's times: 8 per decade from 1 ns to 10⁴ s (105 times)
TIMES = 10.0 ** (np.arange(-72, 33) / 8.0)
#: the times computed by both the infinite wires and the finite loop (the hand-over's check), as fractions of 2L/c: both
#: solutions hold there for any wire, since the far ends cannot act at the gaps before the first round trip (EX3 step I:
#: the check at 1.5 and 3 s held only for thin wires; 5 mm copper's far ends act by 1.5 s)
OVERLAP = (0.5, 1.0)
#: the spectral solution's end and the finite loop's start (s): 2L/c, the engine's default (``LongCircuit.t_return``)
T_SWITCH = 1.0
#: the finite loop's mesh: 16 elements per diffusion length (about 1.8 × the late windows' cost of the default 8).
#: [error in earlier] (review EX3-lines E4) It was chosen for «2.3·10⁻⁶ with 16, 7.2·10⁻⁵ with 8» at 10⁴ s: both are
#: below the inversion's rounding floor there (about 10⁻⁴; 8, 16 and 32 scatter within it, ``thin_wires.LongCircuit``),
#: so the choice is not a measured convergence; it is kept so that the earlier times keep their mesh
MOM = {"n_per_length": 16}
#: the circuit solver's relative tolerance for the lossless loop with the filament (EX3 step I: the default 1e-6 leaves
#: the filament 0.70 K off near 42 s, 1e-8 0.03 K, against an independent method-of-characteristics solution)
LOSSLESS_RELTOL = 1e-8
#: Lenz's bench (arXiv:2501.03896 §II): cables of 50 Ω and 44 ns, a 2.5 V supply
LENZ = {"z0": 50.0, "delay": 44e-9, "V": 2.5, "length": 10.0}


def rise_waveform(V: float, rise: float, n: int = 32):
    """The thin wires' source (``thin_wires.RampStep``: (V/2)(1 − cos(πt/rise)) over the rise) as the circuit solver's
    waveform: a table of n linear pieces (largest departure V·(π/n)²/16, 6·10⁻⁴ V at 12 V and n = 32); an ideal step for
    rise 0."""
    if rise <= 0:
        return K.Step(0.0, 0.0, V)
    ts = np.linspace(0.0, rise, n + 1)
    return K.Table(ts, 0.5 * V * (1.0 - np.cos(np.pi * ts / rise)))


def copper_resistivity() -> float:
    return COPPER_IACS["rho20"]


def lamp_device(T_ambient: float = 293.15):
    return CD.lamp(LAMP, T_ambient)


def lamp_cold_resistance() -> float:
    f = lamp_device()
    return float(f.resistance(f.Ta))


def lamp_hot_resistance() -> float:
    e = CD.LAMPS[LAMP]
    return e["V"] ** 2 / e["P"]


def z0(D: float, a: float) -> float:
    return TL.z0_two_wire(D, a)


def load_resistance(load: str, D: float, a: float) -> float:
    """The load's resistance (Ω): the lamp's cold filament, the lamp's rated (hot) resistance as a fixed resistor,
    Abbott's matched resistor 2Z₀ or the analysis's second case 0.2Z₀ (Z₀ of the two wires)."""
    if load == "lamp":
        return lamp_cold_resistance()
    if load == "hot":
        return lamp_hot_resistance()
    if load == "matched":
        return 2.0 * z0(D, a)
    if load == "tenth":
        return 0.2 * z0(D, a)
    raise ValueError(load)


def power_law_integral(p, t):
    """∫ p dt from t[0] to every t[k] (an array, 0 at t[0]), p taken between two samples as the power law through them,
    p = p_k (t/t_k)^q, q = ln(p_{k+1}/p_k)/ln(t_{k+1}/t_k): exact for a constant (the DC tail), for t^(−1) (the RC line's
    i² R) and for any power of t; linear in t where a sample is not positive. [error in earlier] (review EX3-lines W6)
    The trapezoid in ln t of p·t was used: for a constant it gives (r + 1) ln r/(2(r − 1)) of the integral (r the ratio
    of neighbouring times), 0.69 % high at 8 samples per decade, and the copper loop's lamp energy over 10⁴ s, three
    quarters of it the DC tail, came out 0.58 % high."""
    p, t = np.asarray(p, float), np.asarray(t, float)
    out = np.zeros(t.size)
    for k in range(t.size - 1):
        p0, p1, t0, t1 = p[k], p[k + 1], t[k], t[k + 1]
        if p0 > 0 and p1 > 0 and t0 > 0:
            lr = math.log(t1 / t0)
            a = (math.log(p1 / p0) / lr + 1.0) * lr          # (q + 1) ln r
            seg = p0 * t0 * lr * (math.expm1(a) / a if abs(a) > 1e-12 else 1.0 + 0.5 * a)
        else:
            seg = 0.5 * (p0 + p1) * (t1 - t0)
        out[k + 1] = out[k] + seg
    return out


def filament_temperature_from_heat(fil, E: float) -> float:
    """The filament's temperature if the energy E (J) had all stayed in it (no radiation, no conduction): the upper
    bound of its warming, from the engine's enthalpy of tungsten (bisection on ``Filament.heat``)."""
    if E <= 0:
        return fil.Ta
    lo, hi = fil.Ta, fil.Ta + 1.0
    while fil.heat(hi) < E:
        hi = fil.Ta + 2.0 * (hi - fil.Ta)
        if hi > fil.T_MELT:
            return fil.T_MELT
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if fil.heat(mid) < E else (lo, mid)
    return 0.5 * (lo + hi)


# ------------------------------------------------------------------------------------------------ the history
class History:
    """The whole history of one set-up (see the module's text). ``wires``: "copper" or "lossless"; ``load``: see
    ``load_resistance``; D, a in m; V the source's EMF (V), ``rise`` its raised-cosine rise (s), r_source (Ω)."""

    def __init__(self, *, wires: str, load: str, D: float, a: float, V: float, rise: float, r_source: float = 0.0,
                 times=TIMES):
        self.wires, self.load = wires, load
        self.D, self.a, self.V, self.rise, self.r_source = float(D), float(a), float(V), float(rise), float(r_source)
        self.t = np.asarray(times, float)
        self.rho = copper_resistivity() if wires == "copper" else None
        self.R = load_resistance(load, self.D, self.a)
        self.L = HALF_LIGHT_SECOND
        self.z0 = z0(self.D, self.a)
        self.source = TW.RampStep(self.V, self.rise)
        # the infinite wires up to 2L/c (the engine's default): exact there for any wire, the far ends cannot act at the
        # gaps before the first round trip ([error in earlier] EX3 R14 moved it to min(1 s, the far-end exponent/25),
        # 0.244 s for 5 mm wires, reading a diffusion estimate before 2L/c; fixed in the engine, step I-E)
        self.lc = TW.LongCircuit(a=self.a, D=self.D, L=self.L, resistivity=self.rho, source=self.source,
                                 r_source=self.r_source, r_load=self.R, gap=GAP, mom=MOM)
        self.t_switch = self.lc.t_switch
        self.overlap = tuple(f * self.t_switch for f in OVERLAP)
        self.line = TL.Line.two_wire(self.D, self.a, self.L, resistivity=self.rho) if self.rho else \
            TL.Line.two_wire(self.D, self.a, self.L)
        self.r_wire = self.rho / (math.pi * self.a ** 2) if self.rho else 0.0     # Ω/m, DC
        self.r_loop = 4.0 * self.r_wire * self.L                                 # the four half-light-second wires
        self.l_loop = TL.two_wire_lc(self.D, self.a)[0] * 2.0 * self.L           # the loop's external inductance

    # the wires' current at distances xs by the line theory: a shorted line carries I(x) = I_in cosh γ(l − x)/cosh γl
    def _tem_along(self, s, xs):
        I = self.lc.loop.tem_laplace(s)
        g = complex(self.line.gamma(np.array([complex(s)]))[0])
        den = 1.0 + np.exp(-2.0 * g * self.L)
        return np.array([I] + [I * (np.exp(-g * x) + np.exp(-g * (2.0 * self.L - x))) / den for x in xs])

    def compute(self) -> dict:
        t = self.t
        out = {"t": t, "R": self.R, "z0": self.z0, "r_loop": self.r_loop, "l_loop": self.l_loop,
               "t_switch": self.t_switch}
        n = t.size
        nan = np.full(n, np.nan)
        if self.rho is not None:
            early = t <= self.t_switch
            e = self.lc.bench.response(t[early])
            for k in ("I_source", "I_load", "V_load", "I_common", "I_differential"):
                a_ = nan.copy()
                a_[early] = e[k]
                out[k] = a_
            out["method"] = np.where(early, "spectral", "moments")
            mid_tw, far_tw = nan.copy(), nan.copy()
            xs = [self.L / 2.0, self.L]
            if np.any(~early):
                late_t = np.unique(np.concatenate([t[~early], self.overlap]))
                lt = self.lc.loop.response(late_t, x_monitors=(self.L / 2.0, self.L))
                sel = np.isin(late_t, t[~early])
                ov = np.isin(late_t, self.overlap)
                for k in ("I_source", "I_load", "V_load", "I_common", "I_differential"):
                    out[k][~early] = lt[k][sel]
                mid_tw[~early] = lt["I_bottom_at"][sel, 0]
                far_tw[~early] = lt["I_bottom_at"][sel, 1]
                xs = [float(x[0]) for x in self.lc.loop.monitor_nodes]
                eo = self.lc.bench.response(np.array(self.overlap))
                out["overlap"] = {"t": list(self.overlap), "spectral": eo["I_load"].tolist(),
                                  "moments": lt["I_load"][ov].tolist(),
                                  "max_rel": float(np.max(np.abs(lt["I_load"][ov] / eo["I_load"] - 1.0)))}
            out["I_mid_tw"], out["I_far_tw"] = mid_tw, far_tw
            out["monitor_x"] = xs
            tem = TW.invert(lambda s: self._tem_along(s, xs), t)
            out["I_tem"], out["I_mid_tem"], out["I_far_tem"] = tem[:, 0], tem[:, 1], tem[:, 2]
            out["far_exponent"] = np.array([self.lc.common_far_end_exponent(x) for x in t])
            # the second inversion (Abate & Whitt's Euler) at times of the spectral stage
            te = np.array([x for x in (1e-6, 1e-5, 1e-1) if x <= t[-1] * (1 + 1e-9)])
            if te.size:
                fe = TW.euler(lambda s: self.lc.bench.laplace(s)[1], te)
                fd = self.lc.bench.response(te)["I_load"]
                out["euler"] = {"t": te.tolist(), "euler": (-fe).tolist(), "dehoog": fd.tolist()}
            # the line theory by a second method: Talbot's inversion of the same loop (an ideal step; from 1 ms on the
            # 1.7 ns rise changes nothing at the printed digits)
            tt = np.array([x for x in (1e-3, 1.0, 100.0) if x <= t[-1] * (1 + 1e-9)])
            if tt.size:
                try:
                    st = TL.step_response(tt, [self.line, self.line], self.R, V=self.V,
                                          r_source=self.r_source)["current"]
                    out["talbot"] = {"t": tt.tolist(), "talbot": np.abs(st).tolist(),
                                     "dehoog": np.interp(np.log(tt), np.log(t), out["I_tem"]).tolist()}
                except ValueError as e:      # Talbot's contour refuses a line whose reflections are barely damped
                    out["talbot_refused"] = e.args[0] if e.args else str(e)
            out["dc"] = self.V / (self.R + self.r_source + self.r_loop)
        else:
            sp = t < T_SWITCH        # the round trip of a wave ends the infinite wires' validity at exactly 1 s
            e = self.lc.bench.response(t[sp])
            for k in ("I_source", "I_load", "V_load", "I_common", "I_differential"):
                a_ = nan.copy()
                a_[sp] = e[k]
                out[k] = a_
            out["method"] = np.where(sp, "spectral", "none")
            out["I_mid_tw"] = out["I_far_tw"] = nan.copy()
            out["I_mid_tem"] = out["I_far_tem"] = nan.copy()
            tl = self._lossless_line()
            out.update(tl)
            # before the first reflection the line theory of the infinite line, with the source's rise (exact there)
            out["I_tem"][sp] = e["I_tem"]
            out["dc"] = None
        lump = self._lumped()
        out["I_lumped"] = lump["I"]
        out["burnt_lumped"] = lump["burnt_lumped"]
        if "T_lumped" in lump:
            out["T_lumped"] = lump["T_lumped"]
        # the lamp's energy and its warming bound (the linear lamp's check), from the thin wires' current
        il = out["I_load"]
        ok = np.isfinite(il)
        E = np.full(n, np.nan)
        E[ok] = power_law_integral(il[ok] ** 2 * self.R, t[ok])
        out["E_lamp"] = E
        if self.load == "lamp":
            fil = lamp_device()
            Tb = np.array([filament_temperature_from_heat(fil, x) if np.isfinite(x) else np.nan for x in E])
            out["T_bound"] = Tb
            out["R_change"] = np.array([fil.resistance(x) / fil.resistance(fil.Ta) - 1.0 if np.isfinite(x) else np.nan
                                        for x in Tb])
        return out

    def _lossless_line(self) -> dict:
        """The line theory of the lossless loop, 0 to 10⁴ s, by the circuit solver (Branin's lossless lines); the lamp
        as its filament (it warms as the line charges), any other load as its resistor."""
        t = self.t
        ln = TL.Line.two_wire(self.D, self.a, self.L)
        # the thin wires' source: the same raised-cosine rise (``rise_waveform``; EX3 step I: an ideal step stood here
        # while the solver fired the filament's burn-out event at 1.55 s with the rise, an engine fault fixed in I-E; the
        # ideal step gave the line's current at 1 ns 7.24 mA where the rise gives 4.73 mA)
        src = rise_waveform(self.V, self.rise)
        if self.load == "lamp":
            fil = lamp_device()
            el = CD.as_element(fil, "load", "L", "Rt")
            c = TL.loop_circuit(src, None, ln, ln, r_source=self.r_source, load_element=el)
        else:
            fil = None
            c = TL.loop_circuit(src, self.R, ln, ln, r_source=self.r_source)
        # reltol 1e-8 (LOSSLESS_RELTOL): against step I-E's method-of-characteristics solution the filament is 0.03 K off
        # (0.70 K at the default 1e-6, near 42 s where it heats fastest), for 1.3 × the cost (658 s against 520 s)
        tr = TL.transient(c, float(t[-1]), t_points=t, reltol=LOSSLESS_RELTOL)
        res = tr.run()
        keep = np.isin(res["t"], t)
        tt = res["t"][keep]
        i = -res["i"]["load"][keep]
        out = {"I_tem": np.interp(np.log(t), np.log(tt), i), "tellegen": float(tr.tellegen)}
        out["burnt"] = bool(fil.burnt) if fil is not None else False
        if fil is not None:
            names = list(res["names"])
            T = np.asarray(res["x"])[keep, names.index("load.T")]
            T = np.interp(np.log(t), np.log(tt), T)
            out["T_tem"] = T
            out["lumens_tem"] = np.array([fil.light(float(x))["lumens"] for x in T])
        return out

    def _lumped(self) -> dict:
        """Kirchhoff's lumped laws: the source, the load, the loop's DC resistance and its external inductance in one
        series loop (no capacitance between the wires, no propagation); the lamp as its filament."""
        t = self.t
        c = K.Circuit()
        c.add(K.VSource("V", "a", "0", rise_waveform(self.V, self.rise), r_out=self.r_source))   # the thin wires' rise
        c.add(K.Inductor("Lw", "a", "b", self.l_loop))
        nxt = "b"
        if self.r_loop > 0:
            c.add(K.Resistor("Rw", "b", "c", self.r_loop))
            nxt = "c"
        fil = None
        if self.load == "lamp":
            fil = lamp_device()
            c.add(CD.as_element(fil, "load", nxt, "0"))
        else:
            c.add(K.Resistor("load", nxt, "0", self.R))
        tr = c.transient(float(t[-1]), t_points=t)
        res = tr.run()
        keep = np.isin(res["t"], t)
        tt = res["t"][keep]
        out = {"I": np.interp(np.log(t), np.log(tt), res["i"]["load"][keep])}
        out["burnt_lumped"] = bool(fil.burnt) if fil is not None else False
        if fil is not None:
            names = list(res["names"])
            out["T_lumped"] = np.interp(np.log(t), np.log(tt), np.asarray(res["x"])[keep, names.index("load.T")])
        return out


# ------------------------------------------------------------------------------------------------ the field (FDTD)
class RampProfile:
    """The source's EMF in the grid's units: 0 → 1 by a raised cosine over ``rise`` (m/c) (a class, not a closure, so
    that a world's checkpoint can pickle it)."""

    def __init__(self, rise: float):
        self.rise = float(rise)

    def __call__(self, t):
        if t <= 0:
            return 0.0
        if t >= self.rise:
            return 1.0
        return 0.5 - 0.5 * math.cos(math.pi * t / self.rise)


#: the grid of the field run (E-F's bench, ``ef_gap.py``): cell 5 cm, a box of 8 × 3 × 4 m inside 16 absorbing cells
FIELD = {"dx": 0.05, "lx": 8.0, "ly": 3.0, "lz": 4.0, "margin": 1.5, "pml": 16, "courant": 0.5, "t_end": 16.0,
         "rise": 0.5}
#: the slice drawn: the plane of the wires (y = the wires' plane less half a cell: the cells' centres), cropped
CROP = {"x": (1.0, 7.0), "z": (0.5, 3.5)}
#: the wires' currents are read every 0.25 m along each wire, 3 m either way from the gaps
ALONG = np.round(np.arange(-3.0, 3.0001, 0.25), 6)
#: the box round the lamp: this many cells on either side of the lamp's edge (15 cm), its faces on node planes
BOX_CELLS = 3


class FieldRun:
    """The first 16 m/c (53.4 ns) of the bench by ``core.em.fdtd``: two thin perfectly conducting wires of radius a,
    D = 1 m apart (E-F's lattice-fixed thin-wire model), running from the gaps into the absorbing layers on both sides
    (lines matched there: for this time they are as long as the light-second's), a hard source (EMF 1, R_source) in the
    lower wire's edge at the centre, the lamp a lumped resistor on the upper wire's edge. Units: the grid's (c = 1,
    lengths in m, time in m/c, resistances in η₀, the EMF 1: voltages scale with the source's EMF)."""

    def __init__(self, *, a: float, R_ohm: float, r_source_ohm: float = 0.0):
        p = FIELD
        self.dx = p["dx"]
        self.Y0, self.ZB, self.ZT, self.XC = p["margin"], p["margin"], p["margin"] + 1.0, p["lx"] / 2.0
        self.sim = F.FDTD((p["lx"], p["ly"], p["lz"]), self.dx, courant=p["courant"], boundary="pml",
                          pml=F.PML(cells=p["pml"]))
        lo = -p["pml"] * self.dx * 0.9
        far = p["lx"] + p["pml"] * self.dx * 0.9
        for z in (self.ZB, self.ZT):
            self.sim.add_wire(F.ThinWire([(lo, self.Y0, z), (far, self.Y0, z)], radius=a))
        xg = self.XC + self.dx / 2.0
        self.src = self.sim.add_lumped(F.VoltageSource((xg, self.Y0, self.ZB), "x", RampProfile(p["rise"]), 1.0,
                                                       R=r_source_ohm / ETA0))
        self.lamp = self.sim.add_lumped(F.Resistor((xg, self.Y0, self.ZT), "x", R_ohm / ETA0))
        self.along = {}
        for wire, z in (("bottom", self.ZB), ("top", self.ZT)):
            self.along[wire] = [self.sim.add_current((xg + x, self.Y0, z), "x") for x in ALONG]
        self.i_src = self.sim.add_current((xg, self.Y0, self.ZB), "x")
        # the power crossing the plane half-way between the wires (upwards), 1.5 m either side of the gaps: the grid's
        # own Poynting sum (review EX3-lines W1: the face-centred monitor is not valid next to a thin wire; this plane
        # is 10 cells from both, where the two agree to second order, but the exact sum is the one that balances)
        self.cross = self.sim.add_flux(((self.XC - 1.5, 0.0, self.ZB + 0.5), (self.XC + 1.5, p["ly"], self.ZB + 0.5)),
                                       direction=+1, exact=True)
        # a closed box round the lamp (BOX_CELLS cells either side of its edge, faces on node planes; its x faces cross
        # the upper wire): the energy that enters it (the exact Poynting sum, outward positive) against the lamp's
        # energy and the box's discrete field energy — Poynting's theorem of the grid (the design's §2.5 check)
        h = BOX_CELLS * self.dx
        self.box = ((self.XC - (BOX_CELLS - 1) * self.dx, self.Y0 - h, self.ZT - h),
                    (self.XC + BOX_CELLS * self.dx, self.Y0 + h, self.ZT + h))
        self.box_flux = self.sim.add_flux(self.box, exact=True)
        self.R = R_ohm / ETA0
        ix = (np.arange(int(round(p["lx"] / self.dx))) + 0.5) * self.dx
        iz = (np.arange(int(round(p["lz"] / self.dx))) + 0.5) * self.dx
        self.cx = (ix >= CROP["x"][0]) & (ix <= CROP["x"][1])
        self.cz = (iz >= CROP["z"][0]) & (iz <= CROP["z"][1])
        self.xs, self.zs = ix[self.cx], iz[self.cz]

    @property
    def t(self) -> float:
        return float(self.sim.t)

    def advance_to(self, t_mc: float):
        """Whole steps until the grid's time reaches t_mc (m/c) or passes it by less than one step."""
        n = math.ceil((t_mc - self.sim.t) / self.sim.dt - 1e-6)
        if n > 0:
            self.sim.advance(n)

    def slice(self):
        """Sx, Sz in the plane of the wires (the cells' centres half a cell beside it), cropped: arrays (nz, nx)."""
        pl = ("y", self.Y0)
        sx = self.sim.snapshot("Sx", plane=pl)
        sz = self.sim.snapshot("Sz", plane=pl)
        v = [s["values"][np.ix_(self.cx, self.cz)].T for s in (sx, sz)]
        return v[0], v[1], float(sx["at"])

    def last(self, mid):
        r = self.sim.current(mid)
        return float(r["I"][-1]) if len(r["I"]) else 0.0

    def state(self) -> dict:
        lp = self.sim.lumped(self.lamp)
        sp = self.sim.lumped(self.src)
        fl = self.sim.flux(self.cross)
        out = {"t": self.t,
               "v_lamp": float(lp["v"][-1]) if len(lp["v"]) else 0.0,
               "i_lamp": float(lp["i"][-1]) if len(lp["i"]) else 0.0,
               "p_lamp": float(lp["p"][-1]) if len(lp["p"]) else 0.0,
               "i_src": self.last(self.i_src),
               "p_src": float(-sp["p"][-1]) if len(sp["p"]) else 0.0,
               "p_cross": float(fl["power"][-1]) if len(fl["power"]) else 0.0,
               "bottom": [self.last(m) for m in self.along["bottom"]],
               "top": [self.last(m) for m in self.along["top"]]}
        tl, pl = np.asarray(lp["t"]), np.asarray(lp["p"])
        out["e_lamp"] = float(np.trapezoid(pl, tl)) if tl.size > 1 else 0.0
        # Poynting's theorem on the box round the lamp, in the grid's own sums (every step at t_{n+1/2}, the energy at
        # t_n): the energy in through the faces = the lamp's + the box's field energy (0 at the start), to the rounding
        fb = np.asarray(self.sim.flux(self.box_flux)["power"])
        dt = float(self.sim.dt)
        out["box_in"] = float(-dt * np.sum(fb))
        out["box_lamp"] = float(dt * np.sum(pl))
        out["box_field"] = float(self.sim.box_energy(self.box))
        out["p_box"] = float(-fb[-1]) if fb.size else 0.0
        return out

    def checks(self) -> dict:
        return self.sim.checks().get("wires") or {}


def field_thin_wire(a: float, R_ohm: float, times_s, *, copper: bool, r_source_ohm: float = 0.0):
    """The thin-wire solution of the field run's bench (infinite wires, EMF 1, rise 0.5 m/c): lossless with the grid's
    gap (one cell: E-W's comparison with E-F), or real copper with the 5 cm gap; the lamp's current and the common
    and differential currents at the gaps, in the grid's units (V/η₀ per volt)."""
    w = TW.ParallelWires(a, 1.0, resistivity=copper_resistivity() if copper else None, gap=FIELD["dx"])
    b = TW.TwoWireBench(w, TW.RampStep(1.0, FIELD["rise"] / C0), r_source_ohm, R_ohm)
    r = b.response(np.asarray(times_s, float))
    return {k: r[k] * ETA0 for k in ("I_load", "I_common", "I_differential", "I_source")} | \
        {"V_load": r["V_load"], "I_tem": r["I_tem"] * ETA0}


# ------------------------------------------------------------------------------------------------ Lenz's bench
def lenz_recursion(R: float, N: int) -> list[float]:
    """The paper's own analysis (arXiv:2501.03896, Appendix C, its MATLAB script line by line): the load's voltage in
    the intervals [nT, (n+1)T), T = 88 ns."""
    Z, U = LENZ["z0"], LENZ["V"]
    Ul = [Z / (2 * Z + R) * U]
    Ur = [(Z + R) / (2 * Z + R) * U - U]
    r = R / (R + 2 * Z)
    tt = 2 * Z / (2 * Z + R)
    for i in range(N - 1):
        Ul.append(Ul[i] - Ul[i] - r * Ul[i] - tt * Ur[i])
        Ur.append(Ur[i] - Ur[i] - r * Ur[i] - tt * Ul[i])
    return [U + b - a for a, b in zip(Ul, Ur)]


def lenz_run(R: float, t_end: float, times):
    """Lenz's network in the circuit solver: two lossless 50 Ω lines of 44 ns shorted at their far ends, the supply
    (an ideal 2.5 V step) and the load; the load's voltage at ``times``."""
    ln = TL.Line.lossless(LENZ["z0"], LENZ["delay"], LENZ["length"])
    c = TL.loop_circuit(K.Step(0.0, 0.0, LENZ["V"]), R, ln, ln)
    times = np.asarray(times, float)
    tr = TL.transient(c, t_end, t_points=times[times > 0])
    res = tr.run()
    keep = np.isin(res["t"], times)
    v = (res["v"]["Rt"] - res["v"]["L"])[keep]
    tt = res["t"][keep]
    out = np.zeros(times.size)
    pos = times > 0
    out[pos] = np.interp(times[pos], tt, v)
    return out, float(tr.tellegen)
