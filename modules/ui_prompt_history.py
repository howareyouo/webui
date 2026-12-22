import html

import gradio as gr

from modules import prompt_history, ui_js


def render_history(entries):
    if entries:
        items = []
        for display_index, entry in enumerate(entries, 1):
            if isinstance(entry, str):
                entry = {"prompt": entry, "negative_prompt": ""}
            prompt = entry.get("prompt") or ""
            negative_prompt = entry.get("negative_prompt") or ""
            pinned = bool(entry.get("pinned"))

            negative_html = ""
            if negative_prompt.strip():
                negative_html = (
                    '<span class="prompt-history-negative">'
                    '<span class="prompt-history-negative-label">Negative</span>'
                    f'<span class="prompt-history-negative-text">{html.escape(negative_prompt)}</span>'
                    '</span>'
                )

            item_class = "prompt-history-item pinned" if pinned else "prompt-history-item"
            pin_label = "Unpin" if pinned else "Pin"
            pin_class = f"prompt-history-pin{' pinned' if pinned else ''}"

            items.append(
                f'<button type="button" class="{item_class}" title="Double-click to use this prompt">'
                f'<span class="prompt-history-index">{display_index}</span>'
                '<span class="prompt-history-body">'
                f'<span class="prompt-history-text">{html.escape(prompt)}</span>'
                f'{negative_html}'
                '</span>'
                '<span class="prompt-history-actions">'
                f'<button type="button" class="{pin_class}" data-index="{display_index - 1}" title="{pin_label}" aria-label="{pin_label}">📌</button>'
                f'<button type="button" class="prompt-history-delete" data-index="{display_index - 1}" title="Delete" aria-label="Delete">🗑</button>'
                '</span>'
                '</button>'
            )
        body = f'<div class="prompt-history-list">{"".join(items)}</div>'
    else:
        body = '<div class="prompt-history-empty">No prompts have been generated yet.</div>'

    return (
        '<div class="prompt-history-modal">'
        '<div class="prompt-history-header">'
        '<div class="prompt-history-heading">'
        '<div class="prompt-history-title">Recent prompts</div>'
        '<div class="prompt-history-subtitle">Last 20 txt2img prompts, deduplicated, newest first. Double-click a prompt to use its prompt and negative prompt.</div>'
        '</div>'
        '<button type="button" class="prompt-history-close" title="Close">✕</button>'
        '</div>'
        f'{body}'
        '</div>'
    )


def show_history():
    entries = prompt_history.get_recent_entries()
    return gr.update(value=render_history(entries)), gr.update(visible=True)


def delete_history_item(index: int):
    prompt_history.delete_prompt(index)
    return render_history(prompt_history.get_recent_entries())


def toggle_pin_history_item(index: int):
    prompt_history.toggle_pin(index)
    return render_history(prompt_history.get_recent_entries())


def create_prompt_history_ui(button):
    # Gradio 5 drops `visible=False` components from the DOM, and `visible="hidden"` does
    # not hide a layout container, so the dialog stays rendered and CSS hides it until the
    # popup opens it (see .popup-dialog in html/style.css).
    with gr.Group(elem_id="txt2img_prompt_history_dialog", elem_classes="popup-dialog prompt-history-dialog") as dialog:
        history_content = gr.HTML(elem_id="txt2img_prompt_history_content", value=render_history(prompt_history.get_recent_entries()))

    delete_index_input = gr.Number(visible=False, elem_id="prompt_history_delete_index")
    delete_trigger = gr.Button("delete", visible=False, elem_id="prompt_history_delete_btn")
    delete_trigger.click(
        fn=delete_history_item,
        inputs=[delete_index_input],
        outputs=[history_content],
        api_name="prompt_history_delete",
    )

    pin_index_input = gr.Number(visible=False, elem_id="prompt_history_pin_index")
    pin_trigger = gr.Button("pin", visible=False, elem_id="prompt_history_pin_btn")
    pin_trigger.click(
        fn=toggle_pin_history_item,
        inputs=[pin_index_input],
        outputs=[history_content],
        api_name="prompt_history_pin",
    )

    button.click(
        fn=show_history,
        inputs=[],
        outputs=[history_content, dialog],
    ).then(fn=None, js=ui_js.popup_id("txt2img_prompt_history_dialog"))