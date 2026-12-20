import json

import pytest

from modules import prompt_history


@pytest.fixture(autouse=True)
def isolated_history(tmp_path, monkeypatch):
    monkeypatch.setattr(prompt_history, "HISTORY_FILE", str(tmp_path / "prompt_history.json"))
    monkeypatch.setattr(prompt_history, "_entries", [])
    monkeypatch.setattr(prompt_history, "_loaded", False)


def test_dedupe_keeps_newest_first():
    prompt_history.add_prompt("first")
    prompt_history.add_prompt("second")
    prompt_history.add_prompt("first")

    assert prompt_history.get_recent_prompts() == ["first", "second"]


def test_records_negative_prompt():
    prompt_history.add_prompt("positive", "negative")

    assert prompt_history.get_recent_entries() == [
        {"prompt": "positive", "negative_prompt": "negative"}
    ]


def test_dedupe_by_prompt_keeps_latest_negative_prompt():
    prompt_history.add_prompt("positive", "neg one")
    prompt_history.add_prompt("positive", "neg two")
    prompt_history.add_prompt("positive", "neg one")

    assert prompt_history.get_recent_entries() == [
        {"prompt": "positive", "negative_prompt": "neg one"}
    ]


def test_keeps_only_latest_twenty():
    for i in range(25):
        prompt_history.add_prompt(f"prompt {i}")

    prompts = prompt_history.get_recent_prompts()
    assert len(prompts) == 20
    assert prompts[0] == "prompt 24"
    assert prompts[-1] == "prompt 5"


def test_ignores_empty_prompts():
    prompt_history.add_prompt("")
    prompt_history.add_prompt("   ")
    prompt_history.add_prompt(None)

    assert prompt_history.get_recent_entries() == []


def test_persists_and_reloads(monkeypatch):
    prompt_history.add_prompt("persisted", "neg")

    monkeypatch.setattr(prompt_history, "_entries", [])
    monkeypatch.setattr(prompt_history, "_loaded", False)

    assert prompt_history.get_recent_entries() == [
        {"prompt": "persisted", "negative_prompt": "neg"}
    ]


def test_loads_legacy_string_history(tmp_path, monkeypatch):
    history_file = tmp_path / "prompt_history.json"
    history_file.write_text(json.dumps(["legacy prompt"]), encoding="utf-8")
    monkeypatch.setattr(prompt_history, "HISTORY_FILE", str(history_file))
    monkeypatch.setattr(prompt_history, "_entries", [])
    monkeypatch.setattr(prompt_history, "_loaded", False)

    assert prompt_history.get_recent_entries() == [
        {"prompt": "legacy prompt", "negative_prompt": ""}
    ]
    assert prompt_history.get_recent_prompts() == ["legacy prompt"]


def test_pinned_entries_survive_trim():
    prompt_history.add_prompt("pinned one")
    prompt_history.toggle_pin(0)
    for i in range(25):
        prompt_history.add_prompt(f"prompt {i}")

    prompts = prompt_history.get_recent_prompts()
    assert "pinned one" in prompts
    assert len(prompts) == 20
    assert prompts[0] == "prompt 24"


def test_unpin_removes_pinned_key():
    prompt_history.add_prompt("p")
    assert prompt_history.get_recent_entries()[0] == {"prompt": "p", "negative_prompt": ""}

    prompt_history.toggle_pin(0)
    assert prompt_history.get_recent_entries()[0] == {"prompt": "p", "negative_prompt": "", "pinned": True}

    prompt_history.toggle_pin(0)
    assert prompt_history.get_recent_entries()[0] == {"prompt": "p", "negative_prompt": ""}


def test_pin_persists_for_same_prompt():
    prompt_history.add_prompt("same")
    prompt_history.toggle_pin(0)
    prompt_history.add_prompt("other")
    prompt_history.add_prompt("same")

    entries = prompt_history.get_recent_entries()
    assert entries[0] == {"prompt": "same", "negative_prompt": "", "pinned": True}
    assert entries[1]["prompt"] == "other"
