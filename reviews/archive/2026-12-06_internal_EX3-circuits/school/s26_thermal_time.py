"""S26: the steady-state check's clock. viz.py:353 takes the filament's small-signal thermal time with R_series = 0
(a lamp held at a constant voltage), while the lamp is fed through the leads, the supply's output resistance and,
in Lab part 1, the ammeter's 1.8 ohm burden. Compare tau(R_series = 0) with tau(the actual series resistance), and the
check's state at 6 s (age/tau, the temperature's distance from the steady state at the lamp's voltage) at low voltages.
Run: drun.sh a9 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/school/s26_thermal_time.py"""
from s26_lamp_circuit.engine import bench as B
from lfphys.theories.models import instruments_electric as M

for U in (0.25, 0.5, 1.0, 3.5):
    for inp in ("mA", "A"):
        b = B.Bench(B.Setup(U=U, element="lamp", ammeter="series", input=inp, voltmeter="lamp"))
        k = b.index_at(6.0)
        f = b.filaments["L1"]
        u = b.volt("a", k) - b.volt("b", k)
        T6 = float(b.T["L1"][k])
        rs = 2 * b.r_lead + b.supply.r_out(U) + M.INSTRUMENTS[B.METER]["data"]["burden"][inp]
        tau0 = B.thermal_time(f, T6, u, 0.0)
        # the Thevenin EMF behind rs that gives the lamp its voltage u at T6
        i = u / f.resistance(T6)
        tau_s = B.thermal_time(f, T6, u + i * rs, rs)
        Ts = f.steady_temperature(u)
        print(f"U {U:4.2f} V, {inp:2s} input: T(6 s) {T6:.4f} K, steady at its voltage {Ts:.4f} K, rel {(T6 - Ts) / Ts:+.2e}; "
              f"tau(R_series=0) {tau0:.4f} s (age/tau {6 / tau0:.1f}), tau(R_series={rs:.3f} ohm) {tau_s:.4f} s "
              f"(age/tau {6 / tau_s:.1f})")
