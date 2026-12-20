"""Backup/Restore tab of the Extensions page: saves and restores webui/extension config states."""

import gradio as gr

from modules import config_states, extensions, shared, ui_extension_html, ui_js
from modules.extensions_actions import check_access  # noqa: F401
from modules.ui_common import create_refresh_button
from modules.ui_extension_html import STYLE_PRIMARY, format_commit_date, make_commit_link, make_remote_link  # noqa: F401


def save_config_state(name):
    filename = config_states.save_config_state(name)
    new_value = next(iter(config_states.all_config_states.keys()), "Current")
    new_choices = ["Current"] + list(config_states.all_config_states.keys())
    return gr.Dropdown.update(value=new_value, choices=new_choices), f"<span>Saved current webui/extension state to \"{filename}\"</span>"


def restore_config_state(confirmed, config_state_name, restore_type):
    if config_state_name == "Current":
        return "<span>Select a config to restore from.</span>"
    if not confirmed:
        return "<span>Cancelled.</span>"

    check_access()

    config_state = config_states.all_config_states[config_state_name]

    print(f"*** Restoring webui state from backup: {restore_type} ***")

    if restore_type == "extensions" or restore_type == "both":
        shared.opts.restore_config_state_file = config_state["filepath"]
        shared.opts.save(shared.config_filename)

    if restore_type == "webui" or restore_type == "both":
        config_states.restore_webui_config(config_state)

    shared.state.request_restart()

    return ""


def update_config_states_table(state_name):
    if state_name == "Current":
        config_state = config_states.get_config()
    else:
        config_state = config_states.all_config_states[state_name]

    try:
        code = ui_extension_html.render_config_state_table(config_state, config_states.get_webui_config(), extensions.extensions)
    except Exception as e:
        print(f"[ERROR]: Config states {config_state.get('filepath', '<unknown>')}, {e}")
        code = ui_extension_html.render_corrupt_config_state(config_state)

    return code


def create_tab(blocks):
    """Creates the Backup/Restore tab inside `blocks`, wires its handlers and returns its components."""

    with gr.TabItem("Backup/Restore"):
        with gr.Row(elem_id="extensions_backup_top_row"):
            config_states_list = gr.Dropdown(label="Saved Configs", elem_id="extension_backup_saved_configs", value="Current", choices=["Current"] + list(config_states.all_config_states.keys()))
            create_refresh_button(config_states_list, config_states.list_config_states, lambda: {"choices": ["Current"] + list(config_states.all_config_states.keys())}, "refresh_config_states")
            config_restore_type = gr.Radio(label="State to restore", choices=["extensions", "webui", "both"], value="extensions", elem_id="extension_backup_restore_type")
            config_restore_button = gr.Button(value="Restore Selected Config", variant="primary", elem_id="extension_backup_restore")
        with gr.Row(elem_id="extensions_backup_top_row2"):
            config_save_name = gr.Textbox("", placeholder="Config Name", show_label=False)
            config_save_button = gr.Button(value="Save Current Config")

        config_states_info = gr.HTML("")
        config_states_table = gr.HTML("Loading...")
        blocks.load(fn=update_config_states_table, inputs=[config_states_list], outputs=[config_states_table])

        config_save_button.click(fn=save_config_state, inputs=[config_save_name], outputs=[config_states_list, config_states_info])

        dummy_component = gr.Label(visible=False)
        config_restore_button.click(fn=restore_config_state, _js=ui_js.config_state_confirm_restore(), inputs=[dummy_component, config_states_list, config_restore_type], outputs=[config_states_info])

        config_states_list.change(
            fn=update_config_states_table,
            inputs=[config_states_list],
            outputs=[config_states_table],
        )
