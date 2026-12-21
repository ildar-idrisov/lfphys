"""Review R-E3 (2026-12-19): would a plausible bug pass the new unit tests? Each mutant changes one line of
``core/quantum/sorkin.py`` or ``core/quantum/line_spectrum.py`` (the source read from the repository, edited in
memory, executed as a sibling module and its functions put in place of the originals; nothing is written to the
repository), then runs ``tests/test_sorkin.py`` and ``tests/test_line_spectrum.py`` in a fresh interpreter.

Usage: python re3_mutants.py            (every mutant, a table)
       python re3_mutants.py --prefix S (the mutants of sorkin.py; L: of line_spectrum.py)
       python re3_mutants.py --one NAME (one mutant: patch and run pytest; used by the table)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import types

ROOT = "/lf/lfphys"  # root path: the repository mounted read-only at /lf
TESTS = [f"{ROOT}/tests/test_sorkin.py", f"{ROOT}/tests/test_line_spectrum.py"]

# name: (module, [names to put in place: functions, or "Class.method"], old text, new text, what it breaks)
MUTANTS = {
    "S1_groups_swapped": ("sorkin", ["decompose"],
                          '"triple_cross": sum(terms[f"{s},ABC"] for s in CLOSURES if s != "ABC"),\n'
                          '        "looped_pairs": terms["A,BC"] + terms["B,AC"] + terms["C,AB"],\n'
                          '        "pair_pairs": terms["AB,AC"] + terms["AB,BC"] + terms["AC,BC"],',
                          '"triple_cross": terms["AB,AC"] + terms["AB,BC"] + terms["AC,BC"],\n'
                          '        "looped_pairs": terms["A,BC"] + terms["B,AC"] + terms["C,AB"],\n'
                          '        "pair_pairs": sum(terms[f"{s},ABC"] for s in CLOSURES if s != "ABC"),',
                          "the groups 'triple_cross' and 'pair_pairs' exchanged (the world shows the groups)"),
    "S2_sinha_floor_on_delta": ("sorkin", ["kappa_sinha"],
                                "return _quotient(epsilon(P), delta, delta > f * _scale(P[\"ABC\"]))",
                                "return _quotient(epsilon(P), delta, delta > f * _scale(delta))",
                                "Sinha's flag relative to max delta instead of max P_ABC"),
    "S3_quality_lim_per_aperture": ("sorkin", ["closure_quality"],
                                    "return _quotient(mag[num], mag[j], mag[j] > lim)",
                                    "return _quotient(mag[num], mag[j], mag[j] > 0.0)",
                                    "the quality ratios never flagged (division by a slit's near-zero amplitude)"),
    "L1_parseval_no_2pi": ("line_spectrum", ["parseval_flux"],
                           "out += w[i] / (2 * math.pi * rec.grid.hbar) * rec.flux_at(",
                           "out += w[i] / (rec.grid.hbar) * rec.flux_at(",
                           "parseval_flux without its 1/(2 pi hbar)"),
    "L2_far_field_dF_sign": ("line_spectrum", ["far_field"],
                             "Fh = 0.5 * (Fh + Dh / (1j * k * np.where(c > 0, c, 1.0)))",
                             "Fh = 0.5 * (Fh - Dh / (1j * k * np.where(c > 0, c, 1.0)))",
                             "far_field's outgoing part per angle returns the incoming part"),
    "L3_taper_inverted": ("line_spectrum", ["raised_cosine"],
                          "0.5 * (1.0 - np.cos(math.pi * np.clip(s, 0.0, w) / w))",
                          "0.5 * (1.0 + np.cos(math.pi * np.clip(s, 0.0, w) / w))",
                          "the raised-cosine ramp inverted (1 at the ends, 0 at width)"),
    "L4_recorder_far_field_no_taper": ("line_spectrum", ["LineRecorder.far_field"],
                                       "return far_field(self.F[i], self.x, float(self.k[i]), theta, w, dF,",
                                       "return far_field(self.F[i], self.x, float(self.k[i]), theta, None, dF,",
                                       "LineRecorder.far_field ignores its taper"),
    "L5_face_layer_any_W": ("line_spectrum", ["LineRecorder.check_free"],
                            "if np.max(w) - np.min(w) > 1e-12 * max(np.max(w), 1e-300) or np.min(w) < prev * (1 - 1e-12):",
                            "if False:",
                            "check_free accepts any W beyond the line once W starts (no planarity, no monotony)"),
    "L6_outgoing_kz_min_ignored": ("line_spectrum", ["outgoing"],
                                   "ok = np.abs(kz) >= kz_min * k",
                                   "ok = np.abs(kz) > 0.0",
                                   "outgoing splits the grazing components too"),
    "L7_line_flux_sign": ("line_spectrum", ["line_flux"],
                          "return hbar / m * np.imag(np.conj(psi) * d)",
                          "return -hbar / m * np.imag(np.conj(psi) * d)",
                          "line_flux with the wrong sign (the far field's test compares |A|^2 with it)"),
    "L8_energy_weights_rectangle": ("line_spectrum", ["energy_weights"],
                                    "w[:-1] += 0.5 * d\n    w[1:] += 0.5 * d",
                                    "w[:-1] += d",
                                    "energy weights by the left rectangle rule"),
}


def patch(name: str):
    import importlib
    modname, targets, old, new, _ = MUTANTS[name]
    real = importlib.import_module(f"lfphys.core.quantum.{modname}")
    src = open(real.__file__, encoding="utf-8").read()
    if src.count(old) != 1:
        raise SystemExit(f"mutant {name}: the text to change occurs {src.count(old)} times")
    mut = types.ModuleType(f"lfphys.core.quantum.{modname}_mutant")
    mut.__package__ = "lfphys.core.quantum"
    mut.__file__ = real.__file__
    exec(compile(src.replace(old, new), real.__file__ + " [mutant]", "exec"), mut.__dict__)
    for t in targets:
        if "." in t:
            cls, meth = t.split(".")
            setattr(getattr(real, cls), meth, getattr(getattr(mut, cls), meth))
        else:
            setattr(real, t, getattr(mut, t))
            # functions of the real module that call the target by name see the real module's globals: done above


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--one", choices=list(MUTANTS))
    ap.add_argument("--prefix", default="", help="only the mutants whose names start with this")
    a = ap.parse_args()
    if a.one:
        patch(a.one)
        import pytest
        sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", "-x", "--no-header", *TESTS]))
    print(f"{'mutant':34s} {'unit tests':12s} what it breaks")
    for name, m in MUTANTS.items():
        if not name.startswith(a.prefix):
            continue
        r = subprocess.run([sys.executable, __file__, "--one", name], capture_output=True, text=True)
        last = [ln for ln in r.stdout.splitlines() if ln.strip()][-1:] or ["?"]
        verdict = "PASS (missed)" if r.returncode == 0 else "fail (caught)"
        print(f"{name:34s} {verdict:14s} {m[4]}   [{last[0].strip()[:60]}]", flush=True)


if __name__ == "__main__":
    main()
