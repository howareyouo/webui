// Single source of truth for the element ids that cross the Python/JS seam.
//
// Keys are logical element names; values are id templates where `<tab>` is replaced
// with the tab name ("txt2img", "img2img", "extras"). modules/ui_ids.py parses the
// UI_IDS_TABLE literal out of this file at startup, so a Python elem_id= and a JS
// selector cannot drift apart — renaming an element is a one-line change here.

var UI_IDS_TABLE = {
    "toprow": "<tab>_toprow",
    "actions_column": "<tab>_actions_column",
    "prompt_container": "<tab>_prompt_container",
    "prompt_row": "<tab>_prompt_row",
    "prompt": "<tab>_prompt",
    "prompt_image": "<tab>_prompt_image",
    "neg_prompt_row": "<tab>_neg_prompt_row",
    "neg_prompt": "<tab>_neg_prompt",
    "generate_box": "<tab>_generate_box",
    "interrupt": "<tab>_interrupt",
    "skip": "<tab>_skip",
    "interrupting": "<tab>_interrupting",
    "generate": "<tab>_generate",
    "tools": "<tab>_tools",
    "clear_prompt": "<tab>_clear_prompt",
    "style_apply": "<tab>_style_apply",
    "token_counter": "<tab>_token_counter",
    "token_button": "<tab>_token_button",
    "negative_token_counter": "<tab>_negative_token_counter",
    "negative_token_button": "<tab>_negative_token_button",
    "restore_progress": "<tab>_restore_progress",
    "prompt_history": "txt2img_prompt_history",
    "prompt_analyze": "txt2img_prompt_analyze",
    "results": "<tab>_results",
    "results_panel": "<tab>_results_panel",
    "gallery_container": "<tab>_gallery_container",
    "gallery": "<tab>_gallery",
    "image_buttons": "image_buttons_<tab>",
    "open_folder": "<tab>_open_folder",
    "save": "save_<tab>",
    "save_zip": "save_zip_<tab>",
    "send_to_img2img": "<tab>_send_to_img2img",
    "send_to_inpaint": "<tab>_send_to_inpaint",
    "send_to_extras": "<tab>_send_to_extras",
    "upscale": "<tab>_upscale",
    "download_files": "download_files_<tab>",
    "generation_info": "generation_info_<tab>",
    "generation_info_button": "<tab>_generation_info_button",
    "html_info": "html_info_<tab>",
    "html_info_x": "html_info_x_<tab>",
    "html_log": "html_log_<tab>",
    "extra_tabs": "<tab>_extra_tabs",
    "settings": "<tab>_settings",
    "override_settings": "<tab>_override_settings",
    "width": "<tab>_width",
    "height": "<tab>_height",
    "img2img_mode": "mode_img2img",
    "update_resize_to": "<tab>_update_resize_to"
};

var uiIds = (function () {
    /** Resolve the whole table for one tab: uiIds.tab('txt2img').gallery -> 'txt2img_gallery'. */
    function tab(tabname) {
        const resolved = {};
        for (const key in UI_IDS_TABLE) {
            resolved[key] = UI_IDS_TABLE[key].split('<tab>').join(tabname);
        }
        return resolved;
    }

    return { table: UI_IDS_TABLE, tab };
})();
