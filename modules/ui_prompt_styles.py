import json

import gradio as gr

from modules import shared, ui_common, ui_components, styles

styles_edit_symbol = '\U0001f58c\uFE0F'  # 🖌️
styles_materialize_symbol = '\U0001f4cb'  # 📋
styles_copy_symbol = '\U0001f4dd'  # 📝


def normalize_style_name(name):
    return (name or '').strip()


def validate_style_name(name):
    name = normalize_style_name(name)

    if not name:
        raise ValueError("Style name cannot be empty.")
    if name.startswith("#"):
        raise ValueError("Style name cannot start with '#'.")
    if "\n" in name or "\r" in name:
        raise ValueError("Style name cannot contain line breaks.")

    existing = shared.prompt_styles.styles.get(name)
    if existing is not None and styles.is_divider(existing):
        raise ValueError("This style name is reserved for a list divider.")

    return name


def prune_main_value(value, choices):
    if isinstance(value, str):
        return [value] if value in choices else []
    if not isinstance(value, (list, tuple)):
        return []

    return [name for name in value if name in choices]


def prune_selection_value(value):
    if not isinstance(value, str):
        return ""

    style = shared.prompt_styles.styles.get(value)
    if style is None or styles.is_divider(style):
        return ""

    return value


def select_style(name):
    style = shared.prompt_styles.styles.get(name)
    existing = style is not None
    empty = not name
    divider = existing and styles.is_divider(style)

    if divider:
        prompt, negative_prompt = "", ""
    elif existing:
        prompt = style.prompt or ""
        negative_prompt = style.negative_prompt or ""
    else:
        prompt, negative_prompt = gr.update(), gr.update()

    return (
        prompt,
        negative_prompt,
        gr.update(visible=existing and not divider),
        gr.update(visible=not empty and not divider),
    )


def _no_updates(count):
    return tuple(gr.update() for _ in range(count))


def save_style(name, prompt, negative_prompt, main_value=None):
    try:
        name = validate_style_name(name)
    except ValueError as e:
        gr.Warning(str(e))
        return _no_updates(4)

    existing_style = shared.prompt_styles.styles.get(name)
    path = existing_style.path if existing_style is not None and existing_style.path else str(shared.prompt_styles.default_path)

    if path == styles.DIVIDER_PATH:
        gr.Warning("Style list dividers cannot be saved.")
        return _no_updates(4)

    style = styles.PromptStyle(name, prompt, negative_prompt, path)
    shared.prompt_styles.styles[name] = style
    shared.prompt_styles.save_styles(changed_paths={path})

    choices = shared.prompt_styles.get_style_names()
    return (
        gr.update(choices=choices, value=prune_main_value(main_value, choices)),
        gr.update(choices=choices, value=name),
        gr.update(visible=True),
        gr.update(visible=True),
    )


def delete_style(name, main_value=None):
    if not name:
        return _no_updates(6)

    style = shared.prompt_styles.styles.get(name)
    if style is not None and styles.is_divider(style):
        gr.Warning("Style list dividers cannot be deleted.")
        return _no_updates(6)

    if style is not None:
        path = style.path or str(shared.prompt_styles.default_path)
        shared.prompt_styles.styles.pop(name, None)
        shared.prompt_styles.save_styles(changed_paths={path})

    choices = shared.prompt_styles.get_style_names()
    return (
        gr.update(choices=choices, value=prune_main_value(main_value, choices)),
        gr.update(choices=choices, value=""),
        "",
        "",
        gr.update(visible=False),
        gr.update(visible=False),
    )


def materialize_styles(prompt, negative_prompt, selected_styles):
    selected_styles = [
        name for name in (selected_styles or [])
        if (style := shared.prompt_styles.styles.get(name)) is not None and not styles.is_divider(style)
    ]

    prompt = shared.prompt_styles.apply_styles_to_prompt(prompt, selected_styles)
    negative_prompt = shared.prompt_styles.apply_negative_styles_to_prompt(negative_prompt, selected_styles)

    return [gr.update(value=prompt), gr.update(value=negative_prompt), gr.update(value=[])]


def refresh_styles(main_value=None, selection_value=""):
    choices = shared.prompt_styles.get_style_names()
    return (
        gr.update(choices=choices, value=prune_main_value(main_value, choices)),
        gr.update(choices=choices, value=prune_selection_value(selection_value)),
    )


def reload_styles(main_value=None, selection_value=""):
    shared.prompt_styles.reload()
    return refresh_styles(main_value, selection_value)


def sync_other_style_tabs_js(tabname):
    return f"function(){{ refreshOtherStyleTabs({json.dumps(tabname)}); }}"


class UiPromptStyles:
    def __init__(self, tabname, main_ui_prompt, main_ui_negative_prompt):
        self.tabname = tabname
        self.main_ui_prompt = main_ui_prompt
        self.main_ui_negative_prompt = main_ui_negative_prompt

        with gr.Row(elem_id=f"{tabname}_styles_row"):
            self.dropdown = gr.Dropdown(label="Styles", show_label=False, elem_id=f"{tabname}_styles", choices=shared.prompt_styles.get_style_names(), value=[], multiselect=True, tooltip="Select styles, then use the apply styles button to add them to the prompt.")
            edit_button = ui_components.ToolButton(value=styles_edit_symbol, elem_id=f"{tabname}_styles_edit_button", tooltip="Edit styles")

        self.sync_refresh = gr.Button(visible=False, elem_id=f"sync_refresh_{tabname}_styles")

        with gr.Box(elem_id=f"{tabname}_styles_dialog", elem_classes="popup-dialog") as styles_dialog:
            with gr.Row():
                self.selection = gr.Dropdown(label="Styles", elem_id=f"{tabname}_styles_edit_select", choices=shared.prompt_styles.get_style_names(), value=[], allow_custom_value=True, info="Styles allow you to add custom text to prompt. Use the {prompt} token in style text, and it will be replaced with user's prompt when applying style. Otherwise, style's text will be added to the end of the prompt.")
                refresh_button = ui_components.ToolButton(value=ui_common.refresh_symbol, elem_id=f"refresh_{tabname}_styles", tooltip="Styles: refresh")
                self.materialize = ui_components.ToolButton(value=styles_materialize_symbol, elem_id=f"{tabname}_style_apply_dialog", tooltip="Apply all selected styles from the style selection dropdown in main UI to the prompt.")
                self.copy = ui_components.ToolButton(value=styles_copy_symbol, elem_id=f"{tabname}_style_copy", tooltip="Copy main UI prompt to style.")

            with gr.Row():
                self.prompt = gr.Textbox(label="Prompt", show_label=True, elem_id=f"{tabname}_edit_style_prompt", lines=3, elem_classes=["prompt"])

            with gr.Row():
                self.neg_prompt = gr.Textbox(label="Negative prompt", show_label=True, elem_id=f"{tabname}_edit_style_neg_prompt", lines=3, elem_classes=["prompt"])

            with gr.Row():
                self.save = gr.Button('Save', variant='primary', elem_id=f'{tabname}_edit_style_save', visible=False)
                self.delete = gr.Button('Delete', variant='stop', elem_id=f'{tabname}_edit_style_delete', visible=False)
                self.close = gr.Button('Close', variant='secondary', elem_id=f'{tabname}_edit_style_close')

        sync_js = sync_other_style_tabs_js(tabname)

        self.selection.change(
            fn=select_style,
            inputs=[self.selection],
            outputs=[self.prompt, self.neg_prompt, self.delete, self.save],
            show_progress=False,
        )

        self.save.click(
            fn=save_style,
            inputs=[self.selection, self.prompt, self.neg_prompt, self.dropdown],
            outputs=[self.dropdown, self.selection, self.delete, self.save],
            show_progress=False,
        ).then(fn=None, _js=sync_js, show_progress=False)

        self.delete.click(
            fn=delete_style,
            _js='function(name, mainValue){ if(name == "") return ["", mainValue]; return confirm("Delete style " + name + "?") ? [name, mainValue] : ["", mainValue]; }',
            inputs=[self.selection, self.dropdown],
            outputs=[self.dropdown, self.selection, self.prompt, self.neg_prompt, self.delete, self.save],
            show_progress=False,
        ).then(fn=None, _js=sync_js, show_progress=False)

        refresh_button.click(
            fn=reload_styles,
            inputs=[self.dropdown, self.selection],
            outputs=[self.dropdown, self.selection],
            show_progress=False,
        ).then(fn=None, _js=sync_js, show_progress=False)

        self.sync_refresh.click(
            fn=refresh_styles,
            inputs=[self.dropdown, self.selection],
            outputs=[self.dropdown, self.selection],
            show_progress=False,
        )

        self.setup_apply_button(self.materialize)

        self.copy.click(
            fn=lambda p, n: (p, n),
            inputs=[main_ui_prompt, main_ui_negative_prompt],
            outputs=[self.prompt, self.neg_prompt],
            show_progress=False,
        )

        ui_common.setup_dialog(button_show=edit_button, dialog=styles_dialog, button_close=self.close)

    def setup_apply_button(self, button):
        button.click(
            fn=materialize_styles,
            inputs=[self.main_ui_prompt, self.main_ui_negative_prompt, self.dropdown],
            outputs=[self.main_ui_prompt, self.main_ui_negative_prompt, self.dropdown],
            show_progress=False,
        ).then(fn=None, _js="() => {update_" + self.tabname + "_tokens(); closePopup();}", show_progress=False)
