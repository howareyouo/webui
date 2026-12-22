import gradio as gr

from modules import shared, ui_common, ui_components, styles, ui_js

styles_edit_symbol = '\U0001f58c\uFE0F'  # 🖌️
styles_materialize_symbol = '\U0001f4cb'  # 📋
styles_copy_symbol = '\U0001f4dd'  # 📝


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


def select_style(name, save, delete):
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
        ui_components.hidden_update(existing and not divider, delete),
        ui_components.hidden_update(not empty and not divider, save),
    )


def _no_updates(count):
    return tuple(gr.update() for _ in range(count))


def save_style(name, prompt, negative_prompt, main_value, save, delete):
    try:
        name = shared.prompt_styles.save_style(name, prompt, negative_prompt).name
    except ValueError as e:
        gr.Warning(str(e))
        return _no_updates(4)

    choices = shared.prompt_styles.get_style_names()
    return (
        gr.update(choices=choices, value=prune_main_value(main_value, choices)),
        gr.update(choices=choices, value=name),
        ui_components.hidden_update(True, delete),
        ui_components.hidden_update(True, save),
    )


def delete_style(name, main_value, save, delete):
    if not name:
        return _no_updates(6)

    try:
        shared.prompt_styles.delete_style(name)
    except ValueError as e:
        gr.Warning(str(e))
        return _no_updates(6)

    choices = shared.prompt_styles.get_style_names()
    return (
        gr.update(choices=choices, value=prune_main_value(main_value, choices)),
        gr.update(choices=choices, value=""),
        "",
        "",
        ui_components.hidden_update(False, delete),
        ui_components.hidden_update(False, save),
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


instances = []


def refresh_all_styles(*values):
    """Keeps every tab's style dropdowns in step with the style database."""
    choices = shared.prompt_styles.get_style_names()
    updates = []
    for main_value, selection_value in zip(values[::2], values[1::2]):
        updates.append(gr.update(choices=choices, value=prune_main_value(main_value, choices)))
        updates.append(gr.update(choices=choices, value=prune_selection_value(selection_value)))

    return updates


def setup_tab_switch_refresh(tabs):
    """Every tab builds its own style dropdowns, so refresh them all when a tab is opened."""
    elements = [component for instance in instances for component in (instance.dropdown, instance.selection)]
    if not elements:
        return

    tabs.select(fn=refresh_all_styles, inputs=elements, outputs=elements, show_progress=False)


class UiPromptStyles:
    def __init__(self, tabname, main_ui_prompt, main_ui_negative_prompt):
        self.tabname = tabname
        self.main_ui_prompt = main_ui_prompt
        self.main_ui_negative_prompt = main_ui_negative_prompt
        instances.append(self)

        with gr.Row(elem_id=f"{tabname}_styles_row"):
            self.dropdown = gr.Dropdown(label="Styles", show_label=False, elem_id=f"{tabname}_styles", choices=shared.prompt_styles.get_style_names(), value=[], multiselect=True, tooltip="Select styles, then use the apply styles button to add them to the prompt.")
            edit_button = ui_components.ToolButton(value=styles_edit_symbol, elem_id=f"{tabname}_styles_edit_button", tooltip="Edit styles")

        with gr.Group(elem_id=f"{tabname}_styles_dialog", elem_classes="popup-dialog") as styles_dialog:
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
                self.save = ui_components.hidden(gr.Button, 'Save', variant='primary', elem_id=f'{tabname}_edit_style_save')
                self.delete = ui_components.hidden(gr.Button, 'Delete', variant='stop', elem_id=f'{tabname}_edit_style_delete')
                self.close = gr.Button('Close', variant='secondary', elem_id=f'{tabname}_edit_style_close')

        self.selection.change(
            fn=lambda selection: select_style(selection, self.save, self.delete),
            inputs=[self.selection],
            outputs=[self.prompt, self.neg_prompt, self.delete, self.save],
            show_progress=False,
        )

        self.save.click(
            fn=lambda selection, prompt, negative_prompt, main_value: save_style(selection, prompt, negative_prompt, main_value, self.save, self.delete),
            inputs=[self.selection, self.prompt, self.neg_prompt, self.dropdown],
            outputs=[self.dropdown, self.selection, self.delete, self.save],
            show_progress=False,
        )

        self.delete.click(
            fn=lambda selection, main_value: delete_style(selection, main_value, self.save, self.delete),
            js=ui_js.confirm_delete_style(),
            inputs=[self.selection, self.dropdown],
            outputs=[self.dropdown, self.selection, self.prompt, self.neg_prompt, self.delete, self.save],
            show_progress=False,
        )

        refresh_button.click(
            fn=reload_styles,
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
        ).then(fn=None, js=ui_js.materialize_styles(self.tabname), show_progress=False)
