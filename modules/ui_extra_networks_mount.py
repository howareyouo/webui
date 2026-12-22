"""Mounts extra networks for one UI tab: tabs, editors, refresh buttons, preview wiring and lazy HTML loading."""

import gradio as gr

from modules import ui_extra_networks, ui_js
from modules.images import save_image_with_geninfo
from modules.ui_components import hidden


class ExtraNetworksUi:
    def __init__(self):
        self.pages = None
        """gradio HTML components related to extra networks' pages"""

        self.pages_contents = None
        """HTML content of the above; empty initially, filled when extra pages have to be shown"""

        self.stored_extra_pages = None
        self.user_metadata_editors = []
        self.button_save_preview = None
        self.preview_target_filename = None

        self.tabname = None


def _save_preview(ui, index, images, filename):
    # this function is here for backwards compatibility and likely will be removed soon

    if len(images) == 0:
        print("There is no image in gallery to save as a preview.")
        return [page.create_html(ui.tabname) for page in ui.stored_extra_pages]

    image, geninfo = ui_extra_networks.preview_image_from_gallery(index, images)

    is_allowed = False
    for extra_page in ui.stored_extra_pages:
        if any(ui_extra_networks.path_is_parent(x, filename) for x in extra_page.allowed_directories_for_previews()):
            is_allowed = True
            # preview 图片不带 .preview 后缀, 保存前剥掉页面配置的后缀
            suffix = getattr(extra_page, "local_preview_suffix", "")
            if suffix and filename.endswith(suffix):
                filename = filename[: -len(suffix)]
            break

    assert is_allowed, f'writing to {filename} is not allowed'

    save_image_with_geninfo(image, geninfo, filename)

    return [page.create_html(ui.tabname) for page in ui.stored_extra_pages]


def mount(interface: gr.Blocks, unrelated_tabs, tabname, gallery):
    """Builds the extra-network tabs for `tabname`, wires refresh/selection/preview events and starts lazy loading."""

    ui = ExtraNetworksUi()
    ui.pages = []
    ui.pages_contents = []
    ui.stored_extra_pages = ui_extra_networks.pages_in_preferred_order(ui_extra_networks.extra_pages.copy())
    ui.tabname = tabname

    related_tabs = []

    for page in ui.stored_extra_pages:
        tabname_full = tabname + "_" + page.extra_networks_tabname
        with gr.Tab(page.title, elem_id=tabname_full, elem_classes=["extra-page"]) as tab:
            page_elem = gr.HTML(page.create_html(tabname, empty=True), elem_id=f"{tabname_full}_html", elem_classes="extra-network-html")
            ui.pages.append(page_elem)
            editor = page.create_user_metadata_editor(ui, tabname)
            editor.create_ui()
            ui.user_metadata_editors.append(editor)
            related_tabs.append(tab)

    ui.button_save_preview = hidden(gr.Button, 'Save preview', elem_id=f"{tabname}_save_preview")
    ui.preview_target_filename = hidden(gr.Textbox, 'Preview save filename', elem_id=f"{tabname}_preview_filename")

    for tab in unrelated_tabs:
        tab.select(fn=None, js=ui_js.extra_networks_unrelated_tab_selected(tabname), show_progress=False)

    for page, tab in zip(ui.stored_extra_pages, related_tabs):
        tabname_full = tabname + "_" + page.extra_networks_tabname
        jscode = ui_js.extra_networks_tab_selected(tabname, tabname_full, page.allow_prompt, page.allow_negative_prompt)

        tab.select(fn=None, js=jscode, show_progress=False)

        def refresh():
            for pg in ui.stored_extra_pages:
                pg.refresh()
            create_html()
            return ui.pages_contents

        button_refresh = gr.Button("Refresh", elem_id=f"{tabname_full}_refresh_internal", visible=False)
        button_refresh.click(fn=refresh, outputs=ui.pages).then(fn=lambda: None, js=ui_js.apply_extra_network_filter(tabname_full))

    def create_html():
        ui.pages_contents = [pg.create_html(ui.tabname) for pg in ui.stored_extra_pages]

    def pages_html():
        if not ui.pages_contents:
            create_html()
        return ui.pages_contents

    interface.load(fn=pages_html, outputs=ui.pages).then(fn=lambda: None, js=ui_js.extra_networks_loaded(tabname))

    ui.button_save_preview.click(
        fn=lambda index, images, filename: _save_preview(ui, index, images, filename),
        js=ui_js.save_preview(),
        inputs=[ui.preview_target_filename, gallery, ui.preview_target_filename],
        outputs=[*ui.pages]
    )

    for editor in ui.user_metadata_editors:
        editor.setup_ui(gallery)

    return ui
