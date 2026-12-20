import pytest

from modules import shared
from modules.ui_extra_networks_cards import Cards, quote_js
from modules.ui_extra_networks_catalogue import Catalogue


class FakePage:
    extra_networks_tabname = "textual_inversion"
    allow_negative_prompt = False

    def __init__(self, root):
        self.root = root
        self.catalogue = Catalogue(self)
        self.cards = Cards(self)

    def allowed_directories_for_previews(self):
        return [str(self.root)]


@pytest.fixture
def page(tmp_path, monkeypatch):
    monkeypatch.setattr(shared, "opts", type("O", (), {
        "extra_networks_hidden_models": "When searching",
        "extra_networks_card_show_desc": True,
        "extra_networks_card_description_is_html": False,
    })())
    return FakePage(tmp_path)


CARD_TPL = "{name}|{background_image}|{card_clicked}|{search_only}|{description}|{size}"


def make_item(page, name="alpha", preview=None, filename=None, **overrides):
    filename = filename or str(page.root / f"{name}.bin")
    (page.root / f"{name}.bin").write_bytes(b"x")
    item = {
        "name": name,
        "filename": filename,
        "preview": preview,
        "prompt": "'pos'",
        "local_preview": filename,
        "sort_keys": {},
        "search_terms": [],
        "description": "plain text",
    }
    item.update(overrides)
    return item


def test_item_html_returns_args_dict_without_template(page):
    args = page.cards.item_html("txt2img", make_item(page))

    assert args["name"] == "alpha"
    assert args["prompt"] == "'pos'"
    assert "cardClicked(&#x27;txt2img&#x27;" in args["card_clicked"]
    assert "allow_neg: false" not in args["card_clicked"]
    assert ", false)" in args["card_clicked"]


def test_item_html_formats_template(page):
    html = page.cards.item_html("txt2img", make_item(page), CARD_TPL)

    assert html.startswith("alpha|")
    assert "cardClicked(&#x27;txt2img&#x27;" in html or "cardClicked('txt2img'" in html


def test_item_html_renders_video_preview_for_mp4(page):
    html = page.cards.item_html("txt2img", make_item(page, preview="./thumb?filename=a.mp4&mtime=1"), CARD_TPL)

    assert "<video src=" in html
    assert "autoplay loop muted" in html


def test_item_html_renders_image_preview_otherwise(page):
    html = page.cards.item_html("txt2img", make_item(page, preview="./thumb?filename=a.png&mtime=1"), CARD_TPL)

    assert '<img src=' in html
    assert 'loading="lazy"' in html


def test_item_html_escapes_description_unless_html_flag(page):
    html = page.cards.item_html("txt2img", make_item(page, description="<b>x</b>"), CARD_TPL)
    assert "&lt;b&gt;" in html

    shared.opts.extra_networks_card_description_is_html = True
    html = page.cards.item_html("txt2img", make_item(page, description="<b>x</b>"), CARD_TPL)
    assert "<b>x</b>" in html
    shared.opts.extra_networks_card_description_is_html = False


def test_hidden_models_are_marked_search_only(page):
    (page.root / ".stealth").mkdir()
    hidden = make_item(page, filename=str(page.root / ".stealth" / "x.bin"))
    args = page.cards.item_html("txt2img", hidden)

    assert args["search_only"] == " search_only"


def test_hidden_models_are_dropped_when_never(page, monkeypatch):
    monkeypatch.setattr(shared.opts, "extra_networks_hidden_models", "Never", raising=False)
    (page.root / ".stealth").mkdir()
    hidden = make_item(page, filename=str(page.root / ".stealth" / "x.bin"))

    assert page.cards.item_html("txt2img", hidden, CARD_TPL) == ""


def test_hidden_models_are_shown_when_always(page, monkeypatch):
    monkeypatch.setattr(shared.opts, "extra_networks_hidden_models", "Always", raising=False)
    (page.root / ".stealth").mkdir()
    hidden = make_item(page, filename=str(page.root / ".stealth" / "x.bin"))

    assert page.cards.item_html("txt2img", hidden)["search_only"] == ""


def test_card_view_joins_items_and_uses_none_message(page):
    empty = page.cards.card_view("txt2img", [], none_message="<p>nothing</p>")
    assert empty == "<p>nothing</p>"

    html = page.cards.card_view("txt2img", [make_item(page)], none_message="<p>nothing</p>")
    assert "alpha" in html


def test_pane_expands_pane_template(page, monkeypatch):
    monkeypatch.setattr(page.cards, "pane_tpl", "T:{tabname}/{extra_networks_tabname}/{subdirs_html}/{items_html}")

    html = page.cards.pane("txt2img", items_html="ITEMS", subdirs_html="DIRS")

    assert html == "T:txt2img/textual_inversion/DIRS/ITEMS"


def test_subdirs_html_builds_filter_buttons(page):
    html = page.cards.subdirs_html("txt2img", {"": 1, "a/": 1})

    assert 'applyExtraNetworkFilter("txt2img_textual_inversion", 0, "")' in html
    assert "all" in html
    assert '"a/"' in html


def test_quote_js_escapes():
    assert quote_js('a"b') == "'a\\\"b'"
