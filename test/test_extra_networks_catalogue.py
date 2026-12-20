import json

import pytest

from modules import shared
from modules.ui_extra_networks_catalogue import Catalogue


class FakePage:
    """Implements the three catalogue hooks over a tmp directory."""

    local_preview_suffix = ""
    extra_networks_tabname = "textual_inversion"

    def __init__(self, root):
        self.root = root
        self.catalogue = Catalogue(self)

    def describe_item(self, name, index):
        path = self.root / f"{name}.bin"
        if not path.exists():
            return None
        return {"name": name, "filename": str(path)}

    def list_item_names(self):
        return sorted(p.stem for p in self.root.glob("*.bin"))

    def allowed_directories_for_previews(self):
        return [str(self.root)]


@pytest.fixture
def page(tmp_path, monkeypatch):
    monkeypatch.setattr(shared, "opts", type("O", (), {
        "samples_format": "png",
        "extra_networks_dir_button_function": False,
        "extra_networks_show_hidden_directories": False,
    })())
    monkeypatch.setattr(shared, "natural_sort_key", __import__("modules.util", fromlist=["natural_sort_key"]).natural_sort_key)
    return FakePage(tmp_path)


def test_create_item_builds_defaults_from_describe_fields(page, tmp_path):
    (tmp_path / "alpha.bin").write_bytes(b"x")
    (tmp_path / "alpha.txt").write_text("a description", encoding="utf-8")

    item = page.catalogue.create_item("alpha", 3)

    assert item["name"] == "alpha"
    assert item["filename"] == str(tmp_path / "alpha.bin")
    assert item["description"] == "a description"
    assert item["local_preview"] == str(tmp_path / "alpha.png")
    assert item["sort_keys"]["default"] == 3
    assert item["sort_keys"]["name"] == "alpha.bin"


def test_create_item_finds_preview_image(page, tmp_path):
    (tmp_path / "alpha.bin").write_bytes(b"x")
    (tmp_path / "alpha.preview.png").write_bytes(b"x")

    item = page.catalogue.create_item("alpha")

    assert "./sd_extra_networks/thumb?filename=" in item["preview"]


def test_create_item_returns_none_for_unknown_name(page):
    assert page.catalogue.create_item("missing") is None


def test_list_items_skips_items_described_as_none(page, tmp_path):
    (tmp_path / "a.bin").write_bytes(b"x")
    (tmp_path / "b.bin").write_bytes(b"x")
    (tmp_path / "c.bin").write_bytes(b"x")
    (tmp_path / "b.bin").unlink()

    names = [item["name"] for item in page.catalogue.list_items()]

    assert names == ["a", "c"]


def test_item_store_round_trip(page):
    item = {"name": "x"}
    page.catalogue.store_item("x", item)

    assert page.catalogue.find_item("x") is item
    assert page.catalogue.find_item("y", "dflt") == "dflt"


def test_read_user_metadata_reads_sidecar_json(page, tmp_path):
    (tmp_path / "alpha.bin").write_bytes(b"x")
    (tmp_path / "alpha.json").write_text(json.dumps({"description": "from metadata"}), encoding="utf-8")
    item = {"filename": str(tmp_path / "alpha.bin")}

    page.catalogue.read_user_metadata(item)

    assert item["description"] == "from metadata"
    assert item["user_metadata"] == {"description": "from metadata"}


def test_read_user_metadata_uses_cache_while_file_unchanged(page, tmp_path):
    (tmp_path / "alpha.bin").write_bytes(b"x")
    (tmp_path / "alpha.json").write_text(json.dumps({"description": "v1"}), encoding="utf-8")
    item = {"filename": str(tmp_path / "alpha.bin")}
    page.catalogue.read_user_metadata(item)

    (tmp_path / "alpha.json").write_text(json.dumps({"description": "v2"}), encoding="utf-8")
    item2 = {"filename": str(tmp_path / "alpha.bin")}
    page.catalogue.read_user_metadata(item2)

    assert item2["user_metadata"] == {"description": "v1"}  # mtime/size unchanged -> cached


def test_subdirs_enumerates_visible_directories(page, tmp_path):
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "a" / "empty").mkdir()

    subdirs = page.catalogue.subdirs()

    assert "" in subdirs
    assert "a/" in subdirs
    assert "a/b" in subdirs  # empty directories appear without the trailing slash
    assert "a/empty" in subdirs
    assert ".hidden" not in subdirs


def test_search_terms_from_path_strips_allowed_root(page, tmp_path):
    filename = str(tmp_path / "sub" / "item.bin")

    assert page.catalogue.search_terms_from_path(filename) == "sub/item.bin"
