"""Named builders for every `_js=` string handed to Gradio.

Gradio treats `_js` as opaque JavaScript that runs in the browser before the Python callback.
This module owns that contract on the Python side: a JS global rename or a change in argument
shape is a change here, not a grep across the UI modules.

The strings build on the global aliases kept for extension compatibility (ADR-0001); they are
stable on purpose.
"""

import json


# --- generation tabs -------------------------------------------------------

def on_calc_resolution_hires():
    return "onCalcResolutionHires"


def submit():
    return "submit"


def submit_txt2img_upscale():
    return "submit_txt2img_upscale"


def submit_img2img():
    return "submit_img2img"


def submit_extras():
    return "submit_extras"


def switch_width_height(tabname):
    return f"function(){{switchWidthHeight('{tabname}')}}"


_RESTORE_PROGRESS = {
    "txt2img": "restoreProgressTxt2img",
    "img2img": "restoreProgressImg2img",
}


def restore_progress(tabname):
    return _RESTORE_PROGRESS[tabname]


def switch_to(tabname):
    return f"switch_to_{tabname.replace(' ', '_')}"


def recalculate_prompts(tabname):
    return f"recalculate_prompts_{tabname}"


def get_img2img_tab_index():
    return "get_img2img_tab_index"


def current_img2img_source_resolution():
    return "currentImg2imgSourceResolution"


def update_img2img_resize_to_text_after_changing_image():
    return "updateImg2imgResizeToTextAfterChangingImage"


def start_training_textual_inversion():
    return "start_training_textual_inversion"


def gradio_app_loaded():
    return "() => gradioAppLoaded()"


def extract_image_from_gallery():
    return "extract_image_from_gallery"


# --- toprow ----------------------------------------------------------------

def show_submit_interrupting_placeholder(id_part):
    return 'function(){ showSubmitInterruptingPlaceholder("' + id_part + '"); }'


def confirm_clear_prompt():
    return "confirm_clear_prompt"


# --- gallery / output panel ------------------------------------------------

def selected_gallery_index_xy():
    return "(x, y) => [x, selected_gallery_index()]"


def open_folder():
    return "(y, w) => [y, selected_gallery_index()]"


def generation_info():
    return "function(x, y, z){ return [x, y, selected_gallery_index()] }"


def save_image(zip_archive=False):
    return f"(x, y, z, w) => [x, y, {str(zip_archive).lower()}, selected_gallery_index()]"


def save_preview():
    return "function(x, y, z){return [selected_gallery_index(), y, z]}"


def selected_gallery_index_id(container_id):
    return f"function(x, y, z){{return [selected_gallery_index_id('{container_id}'), y, z]}}"


# --- popup -----------------------------------------------------------------

def popup_id(elem_id):
    return f"function(){{ popupId('{elem_id}'); }}"


def close_popup():
    return "closePopup"


# --- components ------------------------------------------------------------

def input_accordion_checked(accordion_id):
    return 'function(checked){ inputAccordionChecked("' + accordion_id + '", checked); }'


# --- extra networks --------------------------------------------------------

def extra_networks_unrelated_tab_selected(tabname):
    return f"() => extraNetworksUnrelatedTabSelected('{tabname}')"


def extra_networks_tab_selected(tabname, tabname_full, allow_prompt, allow_negative_prompt):
    return f"() => extraNetworksTabSelected('{tabname}', '{tabname_full}_prompts', {str(allow_prompt).lower()}, {str(allow_negative_prompt).lower()}, '{tabname_full}')"


def apply_extra_network_filter(tabname_full):
    return f"() => applyExtraNetworkFilter('{tabname_full}', 1)"


def extra_networks_loaded(tabname):
    return f"{tabname}Loaded"


def extra_networks_refresh_single_card(page_name, tabname, extra_networks_tabname):
    return "function(name){extraNetworksRefreshSingleCard(" + json.dumps(page_name) + "," + json.dumps(tabname) + ", name, " + json.dumps(extra_networks_tabname) + ");}"


def extra_networks_close_popup_and_refresh_single_card(page_name, tabname, extra_networks_tabname):
    return "function(name){closePopup(); extraNetworksRefreshSingleCard(" + json.dumps(page_name) + "," + json.dumps(tabname) + ", name, " + json.dumps(extra_networks_tabname) + ");}"


# --- prompt styles ---------------------------------------------------------

def refresh_other_style_tabs(tabname):
    return f"function(){{ refreshOtherStyleTabs({json.dumps(tabname)}); }}"


def confirm_delete_style():
    return 'function(name, mainValue){ if(name == "") return ["", mainValue]; return confirm("Delete style " + name + "?") ? [name, mainValue] : ["", mainValue]; }'


def materialize_styles(tabname):
    return f"() => {{update_{tabname}_tokens(); closePopup();}}"


# --- settings / extensions -------------------------------------------------

def noop():
    return "function(){}"


def download_localization():
    return "download_localization"


def restart_reload():
    return "restart_reload"


def desired_checkpoint_name():
    return "function(v){ var res = desiredCheckpointName; desiredCheckpointName = ''; return [res || v, null]; }"


def modelmerger():
    return "modelmerger"


def extensions_apply():
    return "extensions_apply"


def extensions_check():
    return "extensions_check"


def config_state_confirm_restore():
    return "config_state_confirm_restore"


# --- seed ------------------------------------------------------------------

def set_random_seed(elem_id):
    return "function(){setRandomSeed('" + elem_id + "')}"
