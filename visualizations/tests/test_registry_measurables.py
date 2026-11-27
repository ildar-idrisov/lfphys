# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A world's measurables and the readout given as a logarithm (EX2b design
``lfphys/sources/explore_EX2b_2026-11-27_design.md`` §7 F3-2; ``registry._check_measurables``).

* ``log10: true`` declares that a measurable holds the base-10 logarithm of its quantity (u37's p-values reach below
  the double's 10⁻³⁰⁸); the player writes it «10^−149.9» (``player/js/explore.js log10Text``, tested in
  ``player/js/tests/explore.test.mjs``);
* such a measurable is a pure number without a ``sigma``, its ``ref`` is a log10 measurable too, and no other measurable
  takes it as its ``sigma`` or ``ref``; only a lab readout without ``sigma`` reads it;
* every world that keeps its measurables in its module's ``MEASURABLES`` has them checked when it is loaded, and every
  world of the repository passes.
"""

from __future__ import annotations

import pytest

from lfviz import registry
from lfviz.i18n import T

P = {"id": "p_binom", "label": T("p (binomial)"), "unit": "", "log10": True}
J = {"id": "j", "label": T("J per trial"), "unit": ""}


def _lab(**instr) -> dict:
    return {"screens": [{"id": "lab", "kind": "lab", "instruments": instr, "steps": []}]}


def test_a_log10_measurable_and_its_reference_pass():
    pub = {"id": "p_pub", "label": T("published"), "log10": True}
    assert registry._check_measurables([P, J, {**P, "id": "p2", "ref": "p_pub"}, pub]) == []
    assert registry._check_measurables([P, {**J, "log10": False}]) == [], "false is the default"


@pytest.mark.parametrize("bad, words", [
    ([{**P, "log10": "yes"}], "log10 is true or false"),
    ([{**P, "log10": 1}], "log10 is true or false"),
    ([{**P, "unit": "s"}], "a pure number"),
    ([{**P, "sigma": "j"}, J], "has no sigma"),
    ([{**P, "ref": "j"}, J], "is a log10 measurable too"),
    ([P, {**J, "ref": "p_binom"}], "a logarithm beside a value"),
    ([P, {**J, "sigma": "p_binom"}], "a logarithm beside a value"),
    ([P, P], "twice"),
    ([{**J, "ref": "nowhere"}], "not another measurable"),
    ([{**J, "sigma": "j"}], "not another measurable"),
    ([{"label": "no id"}], "a map with an id"),
])
def test_a_wrong_declaration_is_refused_with_its_reason(bad, words):
    out = registry._check_measurables(bad)
    assert out and any(words in x for x in out), out


def test_only_a_readout_without_sigma_reads_a_logarithm():
    ok = _lab(pb={"kind": "readout", "reads": "p_binom", "division": 0.1, "error": 0})
    assert registry._check_measurables([P, J], ok) == []
    for d in ({"kind": "counter", "reads": "p_binom", "error": "poisson"},
              {"kind": "ruler", "reads": "p_binom", "division": 0.1},
              {"kind": "readout", "reads": "p_binom", "division": 0.1, "sigma": "j"}):
        out = registry._check_measurables([P, J], _lab(x=d))
        assert any("only a readout without sigma reads a logarithm" in x for x in out), (d, out)
    out = registry._check_measurables([P, J], _lab(x={"kind": "readout", "reads": "j", "division": 0.1, "sigma": "p_binom"}))
    assert any("its sigma 'p_binom' is a log10 measurable" in x for x in out), out


def test_not_a_list():
    assert registry._check_measurables({"id": "x"}) and registry._check_measurables(None)


def test_load_checks_a_worlds_module_measurables(monkeypatch):
    """``registry.load`` checks ``MEASURABLES`` of the world's module: a wrong log10 declaration fails the load."""
    import importlib
    mod = importlib.import_module("u37_bell_test.viz")
    monkeypatch.setattr(mod, "MEASURABLES", [*mod.MEASURABLES, {"id": "p_bad", "label": T("p"), "unit": "s", "log10": True}])
    with pytest.raises(ValueError, match="a log10 measurable is a pure number"):
        registry.load("u37_bell_test")


@pytest.mark.parametrize("viz_id", registry.viz_ids())
def test_every_worlds_measurables_pass(viz_id):
    registry.load(viz_id)  # raises with every problem, the measurables' among them


def test_the_catalogue_marks_an_instrument_that_reads_a_logarithm():
    """The catalogue's instruments carry ``log10`` from the module's ``MEASURABLES`` (``registry.screens_of``), so that
    the printed task sheet (``worksheet.js``, which has no header at hand) lists them «on the log₁₀ scale» as the step
    card does (``lab.js instrumentText``)."""
    viz = registry.load("u37_bell_test")
    instr = next(s for s in registry.screens_of(viz) if s["kind"] == "lab")["instruments"]
    log = {iid for iid, d in instr.items() if d["log10"]}
    assert log and log == {iid for iid, d in instr.items() if d["reads"] in viz["log10_measurables"]}
    assert {"lp_iid", "lp_binom"} <= log and not instr["lp_iid"]["sigma"]
    assert all(d["log10"] is False for iid, d in instr.items() if iid not in log)
    toy = registry.load("u34_orbits")  # a world without a log10 measurable: no instrument marked
    assert not any(d["log10"] for s in registry.screens_of(toy) if s["kind"] == "lab" for d in s["instruments"].values())
