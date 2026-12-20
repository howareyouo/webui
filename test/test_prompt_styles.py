import csv

from modules import styles


def write_styles(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["name", "prompt", "negative_prompt"])
        writer.writeheader()
        writer.writerows(rows)


def make_database(tmp_path):
    p1 = tmp_path / "one.csv"
    p2 = tmp_path / "two.csv"
    write_styles(p1, [{"name": "one", "prompt": "prompt one", "negative_prompt": "neg one"}])
    write_styles(p2, [{"name": "two", "prompt": "prompt two", "negative_prompt": "neg two"}])
    return styles.StyleDatabase([str(p1), str(p2)]), p1, p2


def test_get_style_names_skips_dividers(tmp_path):
    db, _, _ = make_database(tmp_path)

    dividers = [s for s in db.styles.values() if styles.is_divider(s)]
    assert len(dividers) == 2
    assert all(d.prompt == "" and d.negative_prompt == "" for d in dividers)
    assert db.get_style_names() == ["one", "two"]
    assert len(db.get_style_names(include_dividers=True)) == 4


def test_save_styles_only_writes_changed_paths(tmp_path):
    db, p1, p2 = make_database(tmp_path)
    p1_before = p1.read_text(encoding="utf-8-sig")

    db.styles["two"] = styles.PromptStyle("two", "updated", "updated neg", str(p2))
    db.save_styles(changed_paths={str(p2)})

    assert p1.read_text(encoding="utf-8-sig") == p1_before
    assert not (tmp_path / "one.csv.bak").exists()
    assert (tmp_path / "two.csv.bak").exists()

    reloaded = styles.StyleDatabase([str(p1), str(p2)])
    assert reloaded.styles["one"].prompt == "prompt one"
    assert reloaded.styles["two"].prompt == "updated"
    assert reloaded.styles["two"].negative_prompt == "updated neg"


def test_save_styles_after_deleting_last_style(tmp_path):
    db, p1, p2 = make_database(tmp_path)
    db.styles.pop("two")
    db.save_styles(changed_paths={str(p2)})

    reloaded = styles.StyleDatabase([str(p1), str(p2)])
    assert "two" not in reloaded.styles
    assert reloaded.styles["one"].prompt == "prompt one"
    assert reloaded.get_style_names() == ["one"]


def test_merge_prompts_handles_none():
    assert styles.merge_prompts(None, "base") == "base"
    assert styles.merge_prompts("style", None) == "style"
    assert styles.merge_prompts("style, {prompt}", None) == "style, "
