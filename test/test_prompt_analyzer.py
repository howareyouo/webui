import sys

from modules import prompt_analyzer


def test_empty_prompt():
    result = prompt_analyzer.analyze_prompt("")
    assert result["empty"] is True
    assert result["optimized"] == ""


def test_break_splits_chunks():
    prompt = "a girl, red hair\nBREAK simple background"
    result = prompt_analyzer.analyze_prompt(prompt)
    assert [c["text"] for c in result["chunks"]] == ["a girl, red hair", "simple background"]


def test_weight_is_per_item_not_per_word():
    result = prompt_analyzer.analyze_prompt("(a, b, c:1.5), d")
    chunk = result["chunks"][0]
    assert chunk["text"] == "a, b, c, d"


def test_group_weight_issue_reported():
    result = prompt_analyzer.analyze_prompt("(a, b, c:1.5), d")
    messages = [i["message"] for i in result["issues"]]
    assert any("1.5" in m and "整组" in m for m in messages)


def test_filler_words_reported_and_dropped():
    result = prompt_analyzer.analyze_prompt("masterpiece, 8k raw, a girl")
    assert any("填充词" in i["message"] for i in result["issues"])
    assert "masterpiece" not in result["optimized"].split()
    assert "8k" not in result["optimized"]


def test_contradiction_reported():
    result = prompt_analyzer.analyze_prompt("photo-realistic, unreal engine, landscape")
    assert any("矛盾" in i["message"] for i in result["issues"])


def test_long_run_split_into_tags():
    result = prompt_analyzer.analyze_prompt("Off Shoulder Long Sleeve Slim Fitted Tee Casual Blouse")
    optimized = result["optimized"]
    assert "Off Shoulder," in optimized
    assert "Long Sleeve" in optimized
    assert "Slim Fitted" in optimized


def test_optimized_preserves_weights():
    result = prompt_analyzer.analyze_prompt("(blunt bangs:.5)")
    assert result["optimized"] == "(blunt bangs:0.5)"


def test_token_counter_fallback_used_without_clip(monkeypatch):
    class NoClip:
        clip = None

    monkeypatch.setitem(sys.modules, "modules.sd_hijack", NoClip())
    result = prompt_analyzer.analyze_prompt("one two three four")
    assert result["token_count"] == 4
