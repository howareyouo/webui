import re

import pytest

from modules import ui_ids


def test_table_parses_from_javascript_uiIds():
    table = ui_ids.table()

    assert table["gallery"] == "<tab>_gallery"
    assert table["save"] == "save_<tab>"
    assert table["img2img_mode"] == "mode_img2img"
    assert set(table) >= {"generate", "interrupt", "gallery", "prompt", "neg_prompt", "width", "height", "extra_tabs"}


def test_tab_resolves_templates_and_static_ids():
    txt2img = ui_ids.tab("txt2img")
    img2img = ui_ids.tab("img2img")

    assert txt2img.gallery == "txt2img_gallery"
    assert txt2img.generate == "txt2img_generate"
    assert txt2img.save == "save_txt2img"
    assert img2img.save == "save_img2img"
    assert img2img.img2img_mode == "mode_img2img"
    assert img2img.update_resize_to == "img2img_update_resize_to"


def test_every_id_is_a_valid_dom_id_for_all_tabs():
    id_pattern = re.compile(r"^[A-Za-z0-9_-]+$")

    for tabname in ("txt2img", "img2img", "extras"):
        for key, resolved in vars(ui_ids.tab(tabname)).items():
            assert id_pattern.match(resolved), f"{tabname}.{key} -> {resolved!r}"


def test_table_has_no_unresolved_placeholder_after_resolution():
    for tabname in ("txt2img", "img2img", "extras"):
        assert not any("<tab>" in resolved for resolved in vars(ui_ids.tab(tabname)).values())
