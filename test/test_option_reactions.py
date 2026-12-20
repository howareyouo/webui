import pytest

from modules import option_reactions
from modules.options import OptionInfo, Options


@pytest.fixture
def registry(monkeypatch):
    """A clean reaction registry per test (the real one is process-global)."""
    monkeypatch.setattr(option_reactions, "_reactions", {})
    return option_reactions


def make_opts():
    return Options({"demo": OptionInfo("old", label="Demo")})


def test_set_dispatches_registered_reactions_in_order(registry):
    opts = make_opts()
    seen = []
    registry.register("demo", lambda: seen.append("a"))
    registry.register("demo", lambda: seen.append("b"))

    assert opts.set("demo", "new") is True
    assert seen == ["a", "b"]
    assert opts.data["demo"] == "new"


def test_set_without_value_change_skips_reactions(registry):
    opts = make_opts()
    seen = []
    registry.register("demo", lambda: seen.append("a"))

    assert opts.set("demo", "old") is False
    assert seen == []


def test_failing_reaction_rolls_back_the_value(registry):
    opts = make_opts()

    def boom():
        raise RuntimeError("reaction failed")

    registry.register("demo", boom)

    assert opts.set("demo", "new") is False
    assert opts.data["demo"] == "old"


def test_onchange_facade_accumulates_instead_of_overwriting(registry):
    opts = make_opts()
    seen = []
    opts.onchange("demo", lambda: seen.append(1), call=False)
    opts.onchange("demo", lambda: seen.append(2), call=False)

    opts.set("demo", "x")

    assert seen == [1, 2]
    assert len(registry.reactions("demo")) == 2


def test_onchange_facade_calls_immediately_when_asked(registry):
    opts = make_opts()
    seen = []

    opts.onchange("demo", lambda: seen.append("startup"), call=True)

    assert seen == ["startup"]


def test_run_callbacks_false_skips_dispatch(registry):
    opts = make_opts()
    seen = []
    registry.register("demo", lambda: seen.append("a"))

    assert opts.set("demo", "new", run_callbacks=False) is True
    assert seen == []


def test_legacy_optioninfo_onchange_slot_still_runs(registry):
    legacy = Options({"demo": OptionInfo("old", label="Demo", onchange=lambda: None)})
    seen = []
    legacy.data_labels["demo"].onchange = lambda: seen.append("legacy")

    legacy.set("demo", "new")

    assert seen == ["legacy"]
