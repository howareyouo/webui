"""Contract snapshots for the `_js` adapter layer (modules/ui_js.py).

Gradio's `_js` argument is an opaque string that runs in the browser before the
Python callback. These tests pin the exact string each builder emits, so the
Python <-> browser-global contract (kept alive by the aliases of ADR-0001)
breaks a test instead of silently breaking a button.
"""

from pathlib import Path

import pytest

from modules import ui_js


MODULES_DIR = Path(__file__).parent.parent / "modules"


@pytest.mark.parametrize(
    ("builder", "expected"),
    [
        (ui_js.on_calc_resolution_hires(), "onCalcResolutionHires"),
        (ui_js.submit(), "submit"),
        (ui_js.submit_txt2img_upscale(), "submit_txt2img_upscale"),
        (ui_js.submit_img2img(), "submit_img2img"),
        (ui_js.submit_extras(), "submit_extras"),
        (ui_js.switch_width_height("txt2img"), "function(){switchWidthHeight('txt2img')}"),
        (ui_js.switch_width_height("img2img"), "function(){switchWidthHeight('img2img')}"),
        (ui_js.restore_progress("txt2img"), "restoreProgressTxt2img"),
        (ui_js.restore_progress("img2img"), "restoreProgressImg2img"),
        (ui_js.switch_to("img2img"), "switch_to_img2img"),
        (ui_js.switch_to("modal"), "switch_to_modal"),
        (ui_js.recalculate_prompts("txt2img"), "recalculate_prompts_txt2img"),
        (ui_js.get_img2img_tab_index(), "get_img2img_tab_index"),
        (ui_js.current_img2img_source_resolution(), "currentImg2imgSourceResolution"),
        (ui_js.update_img2img_resize_to_text_after_changing_image(), "updateImg2imgResizeToTextAfterChangingImage"),
        (ui_js.start_training_textual_inversion(), "start_training_textual_inversion"),
        (ui_js.gradio_app_loaded(), "() => gradioAppLoaded()"),
        (ui_js.extract_image_from_gallery(), "extract_image_from_gallery"),
        (ui_js.show_submit_interrupting_placeholder("txt2img"), 'function(){ showSubmitInterruptingPlaceholder("txt2img"); }'),
        (ui_js.confirm_clear_prompt(), "confirm_clear_prompt"),
        (ui_js.selected_gallery_index_xy(), "(x, y) => [x, selected_gallery_index()]"),
        (ui_js.open_folder(), "(y, w) => [y, selected_gallery_index()]"),
        (ui_js.generation_info(), "function(x, y, z){ return [x, y, selected_gallery_index()] }"),
        (ui_js.save_image(), "(x, y, z, w) => [x, y, false, selected_gallery_index()]"),
        (ui_js.save_image(zip_archive=True), "(x, y, z, w) => [x, y, true, selected_gallery_index()]"),
        (ui_js.save_preview(), "function(x, y, z){return [selected_gallery_index(), y, z]}"),
        (ui_js.selected_gallery_index_id("img2img_gallery_container"), "function(x, y, z){return [selected_gallery_index_id('img2img_gallery_container'), y, z]}"),
        (ui_js.popup_id("txt2img_prompt_history_dialog"), "function(){ popupId('txt2img_prompt_history_dialog'); }"),
        (ui_js.close_popup(), "closePopup"),
        (ui_js.input_accordion_checked("img2img_mode"), 'function(checked){ inputAccordionChecked("img2img_mode", checked); }'),
        (ui_js.extra_networks_unrelated_tab_selected("txt2img"), "() => extraNetworksUnrelatedTabSelected('txt2img')"),
        (ui_js.extra_networks_tab_selected("txt2img", "txt2img_lora", True, False), "() => extraNetworksTabSelected('txt2img', 'txt2img_lora_prompts', true, false, 'txt2img_lora')"),
        (ui_js.apply_extra_network_filter("txt2img_lora"), "() => applyExtraNetworkFilter('txt2img_lora', 1)"),
        (ui_js.extra_networks_loaded("txt2img"), "txt2imgLoaded"),
        (
            ui_js.extra_networks_refresh_single_card("Lora", "txt2img", "txt2img_lora"),
            'function(name){extraNetworksRefreshSingleCard("Lora","txt2img", name, "txt2img_lora");}',
        ),
        (
            ui_js.extra_networks_close_popup_and_refresh_single_card("Lora", "txt2img", "txt2img_lora"),
            'function(name){closePopup(); extraNetworksRefreshSingleCard("Lora","txt2img", name, "txt2img_lora");}',
        ),
        (ui_js.refresh_other_style_tabs("txt2img"), 'function(){ refreshOtherStyleTabs("txt2img"); }'),
        (
            ui_js.confirm_delete_style(),
            'function(name, mainValue){ if(name == "") return ["", mainValue]; return confirm("Delete style " + name + "?") ? [name, mainValue] : ["", mainValue]; }',
        ),
        (ui_js.materialize_styles("txt2img"), "() => {update_txt2img_tokens(); closePopup();}"),
        (ui_js.noop(), "function(){}"),
        (ui_js.download_localization(), "download_localization"),
        (ui_js.restart_reload(), "restart_reload"),
        (ui_js.desired_checkpoint_name(), "function(v){ var res = desiredCheckpointName; desiredCheckpointName = ''; return [res || v, null]; }"),
        (ui_js.modelmerger(), "modelmerger"),
        (ui_js.extensions_apply(), "extensions_apply"),
        (ui_js.extensions_check(), "extensions_check"),
        (ui_js.config_state_confirm_restore(), "config_state_confirm_restore"),
        (ui_js.set_random_seed("seed"), "function(){setRandomSeed('seed')}"),
    ],
)
def test_js_builder_emits_the_pinned_contract(builder, expected):
    assert builder == expected


def test_switch_to_converts_spaces_to_underscores():
    assert ui_js.switch_to("extras single") == "switch_to_extras_single"


def test_restore_progress_rejects_unknown_tab():
    with pytest.raises(KeyError):
        ui_js.restore_progress("extras")


def test_no_raw_js_string_literals_in_ui_modules():
    """Every `_js` string must come from ui_js so the contract has one owner.

    .pyi stubs carry the literal only as type-checker documentation.
    """
    offenders = []
    for path in MODULES_DIR.rglob("*.py"):
        if path.name == "ui_js.py":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            if '_js="' in line or "_js='" in line:
                offenders.append(f"{path.relative_to(MODULES_DIR)}:{lineno}")
    assert offenders == []
