# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""CPU time of the sources of core.em.magnetic_field: one point, 1e4 points, lines, forces."""
import argparse, time
import numpy as np
from lfphys.core.em import magnetic_field as mf, induction as ind
argparse.ArgumentParser(description=__doc__).parse_args()

def best(f, n, rep=7):
    f(); t = []
    for _ in range(rep):
        a = time.perf_counter()
        for _ in range(n): f()
        t.append((time.perf_counter() - a) / n)
    return min(t)

W = ind.Winding("circle", 0.065, 0.02, 0.02, 154)
pair = mf.Coil(W, 1.0, (0, 0, -0.035)) + mf.Coil(W, 1.0, (0, 0, 0.035))
th = np.linspace(0, 2*np.pi, 101)
cir = mf.Filament(np.stack([0.05*np.cos(th), 0.05*np.sin(th), 0*th], -1), 1.0)
cyl = mf.Magnet(ind.Cylinder(0.005, 0.01, 1.3), (0, 0, 0))
cub = mf.Magnet(mf.Cuboid((0.01, 0.01, 0.01), 1.2), (0, 0, 0))
wire = mf.Filament([[0, 0, -1.0], [0, 0, 1.0]], 5.0)
ax = np.linspace(-0.05, 0.05, 41)
G = np.stack(np.meshgrid(ax, ax, ax, indexing="ij"), -1)
tab = pair.B(G)
fm = {m: mf.FieldMap((ax, ax, ax), tab, method=m) for m in ("linear", "cubic")}
nr = mf.near(pair, (0, 0, 0), 0.04)
rng = np.random.default_rng(0)
P = rng.uniform(-0.022, 0.022, (10000, 3)); p1 = np.array([0.011, 0.007, 0.004]); pt = tuple(p1)
print("source                       one point us     1e4 points ms")
for name, s in (("near(pair)", nr), ("pair of thick coils", pair), ("straight wire", wire), ("filament, 100 segments", cir),
                ("cylinder magnet", cyl), ("cuboid magnet", cub), ("map, linear", fm["linear"]), ("map, cubic", fm["cubic"])):
    kw = {} if name.startswith("near") else {"singular": "nan"}
    print(f"{name:28s} {1e6*best(lambda: s.B(p1), 200 if 'near' in name else 20):10.1f} {1e3*best(lambda: s.B(P, **kw), 1, 5):14.1f}")
print(f"near(pair), a tuple in        {1e6*best(lambda: nr.B(pt), 200):8.1f}")
print(f"near() itself, ms             {1e3*best(lambda: mf.near(pair, (0,0,0), 0.04), 1, 5):8.1f}")
m2 = mf.Magnet(ind.Cylinder(0.005, 0.01, 1.3), (0, 0, 0.012))
print(f"force between two magnets, ms {1e3*best(lambda: mf.force_on_magnet(cyl, m2), 1, 3):8.1f}")
print(f"force_on_current, wire in pair, ms {1e3*best(lambda: mf.force_on_current(mf.Filament([[-.03,0,0],[.03,0,0]],5.0), pair), 1, 3):8.1f}")
s16 = mf.flux_seeds(cyl, (0, 0, 0.0051), (0.0049, 0, 0.0051), 16, about=((0, 0, 0), (0, 0, 1)))[0]
def L(): return mf.field_line(cyl, s16, 0.3)
print(f"16 lines of a magnet, 0.3 m, ms {1e3*best(L, 1, 3):8.1f}")
s16 = mf.flux_seeds(pair, (0, 0, 0), (0.05, 0, 0), 16, about=((0, 0, 0), (0, 0, 1)))[0]
print(f"16 lines of the pair, 0.3 m, ms {1e3*best(lambda: mf.field_line(pair, s16, 0.3), 1, 3):8.1f}")
