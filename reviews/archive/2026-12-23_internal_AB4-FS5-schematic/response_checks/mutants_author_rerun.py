# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""P-FS5: F-S5's own 42 mutants (the list M of the step's mutate.py, kept outside the repository, read by ast) on the
processed schematic.js, each applied alone to a copy of visualizations/ and the Node test run; a mutant whose text the
processing replaced is run as its successor (SUCCESSORS: the same change in the new code).
Run (node image with python3): python3 mutants_author_rerun.py <mutate.py> <copy of visualizations/>"""
import argparse, ast, pathlib, subprocess

SUCCESSORS = {
    "magnet z unit": ("C = add(C0, u0, m(z))", "C = add(C0, u0, z)"),
    "coil side": ("const side = p.side === 1 || p.side === -1 ? p.side : ref < 0 ? -1 : 1", "const side = p.side === 1 || p.side === -1 ? p.side : ref < 0 ? 1 : -1"),
    "ring arm": ("const out = k ? [-b[0], -b[1]] : b, R = add(P, out, arm);", "const out = k ? b : [-b[0], -b[1]], R = add(P, out, arm);"),
    "masses base": ("base = th / 2, rod", "base = th, rod"),
    "masses hanger": ("total_g: p.n * p.mass_g + num(p.hanger_g, 0)", "total_g: p.n * p.mass_g"),
    "pulley frame": ("m(num(p.frame_m, 1.6 * p.radius_m))", "m(num(p.frame_m, 1.5 * p.radius_m))"),
    "dyn hook +x": ("Bh = add(H, e, m(p.rod_m) + x); }", "Bh = add(H, e, m(p.rod_m) - x); }"),
    "bbox bodies": ("  const B = bodyExtent(L);\n  if (B) {", "  const B = null;\n  if (B) {"),
    "compose validate": ("  bodyExtent(L);  // the bodies drawn to scale", "  // bodyExtent(L);  // the bodies drawn to scale"),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mutate_py"); ap.add_argument("copy")
    a = ap.parse_args()
    tree = ast.parse(pathlib.Path(a.mutate_py).read_text(encoding="utf-8"))
    M = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "M")
    f = pathlib.Path(a.copy) / "player/js/schematic.js"
    orig = f.read_text(encoding="utf-8")
    out, killed, valid = [], 0, 0
    for k, (name, old, new) in enumerate(M):
        tag = ""
        if orig.count(old) != 1 and name in SUCCESSORS:
            old, new = SUCCESSORS[name]; tag = " (successor)"
        if orig.count(old) != 1:
            out.append(f"m{k:02d} BAD-FIND({orig.count(old)}) {name}"); continue
        f.write_text(orig.replace(old, new), encoding="utf-8")
        r = subprocess.run(["node", "--test", "player/js/tests/schematic.test.mjs"], cwd=a.copy, capture_output=True)
        valid += 1; killed += r.returncode != 0
        out.append(f"m{k:02d} {'killed' if r.returncode else 'SURVIVED'} {name}{tag}")
    f.write_text(orig, encoding="utf-8")
    print("\n".join(out)); print(f"{killed}/{valid} killed")


if __name__ == "__main__":
    main()
