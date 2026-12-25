"""Output panel for a generation tab: gallery, save/zip, send-to buttons, infotext and gallery-indexed JS wiring."""

import dataclasses
import os

import gradio as gr

from modules import call_queue, shared, ui_common, ui_ids, ui_tempdir, util, ui_js
import modules.scripts
from modules import ui_output_files
from modules.ui_components import ToolButton, hidden
import modules.ui_paste_params as parameters_copypaste

folder_symbol = '\U0001f4c2'  # 📂


def update_generation_info(generation_info, html_info, img_index):
    return ui_output_files.format_generation_info(generation_info, html_info, img_index), gr.update()


def _save_files(js_data, images, do_make_zip, index):
    fullfns, filename = ui_output_files.save_files(js_data, images, do_make_zip, index)
    return gr.update(value=fullfns, visible=True), ui_common.plaintext_to_html(f"Saved: {filename}")


@dataclasses.dataclass
class OutputPanel:
    gallery = None
    generation_info = None
    infotext = None
    html_log = None
    button_upscale = None

    def outputs(self, *, include_infotext: bool = True):
        """The components the event returns a value for, in callback order.

        Extras callbacks return no infotext; generation tabs do.
        """
        result = [self.gallery, self.generation_info]
        if include_infotext:
            result.append(self.infotext)
        result.append(self.html_log)
        return result


def _open_folder(path, images=None, index=None):
    if shared.cmd_opts.hide_ui_dir_config:
        return

    try:
        if 'Sub' in shared.opts.open_dir_button_choice:
            item = images[index]
            name = item[0] if isinstance(item, (tuple, list)) else item.get("name", "")
            image_dir = os.path.split(name.rsplit('?', 1)[0])[0]
            if 'temp' in shared.opts.open_dir_button_choice or not ui_tempdir.is_gradio_temp_path(image_dir):
                path = image_dir
    except Exception:
        pass

    util.open_folder(path)


def _build_buttons(tabname, res):
    ids = ui_ids.tab(tabname)

    open_folder_button = ToolButton(folder_symbol, elem_id=ids.open_folder, visible=not shared.cmd_opts.hide_ui_dir_config, tooltip="Open images output directory.")

    save = save_zip = None
    if tabname != "extras":
        save = ToolButton('💾', elem_id=ids.save, tooltip=f"Save the image to a dedicated directory ({shared.opts.outdir_save}).")
        save_zip = ToolButton('🗃️', elem_id=ids.save_zip, tooltip=f"Save zip archive with images to a dedicated directory ({shared.opts.outdir_save})")

    buttons = {
        'img2img': ToolButton('🖼️', elem_id=ids.send_to_img2img, tooltip="Send image and generation parameters to img2img tab."),
        'inpaint': ToolButton('🎨️', elem_id=ids.send_to_inpaint, tooltip="Send image and generation parameters to img2img inpaint tab."),
        'extras': ToolButton('📐', elem_id=ids.send_to_extras, tooltip="Send image and generation parameters to extras tab.")
    }

    if tabname == 'txt2img':
        res.button_upscale = ToolButton('✨', elem_id=ids.upscale, tooltip="Create an upscaled version of the current image using hires fix settings.")

    return open_folder_button, save, save_zip, buttons


def _wire_save_panel(tabname, res, save, save_zip):
    ids = ui_ids.tab(tabname)

    download_files = gr.File(None, file_count="multiple", interactive=False, show_label=False, visible=False, elem_id=ids.download_files)

    with gr.Group():
        res.infotext = gr.HTML(elem_id=ids.html_info, elem_classes="infotext")
        res.html_log = gr.HTML(elem_id=ids.html_log, elem_classes="html-log")

        res.generation_info = gr.Textbox(visible=False, elem_id=ids.generation_info)
        if tabname == 'txt2img' or tabname == 'img2img':
            generation_info_button = hidden(gr.Button, elem_id=ids.generation_info_button)
            generation_info_button.click(
                fn=update_generation_info,
                js=ui_js.generation_info(),
                inputs=[res.generation_info, res.infotext, res.infotext],
                outputs=[res.infotext, res.infotext],
                show_progress=False,
            )

        save_kwargs = dict(
            fn=call_queue.wrap_gradio_call_no_job(_save_files),
            inputs=[
                res.generation_info,
                res.gallery,
                res.infotext,
                res.infotext,
            ],
            outputs=[
                download_files,
                res.html_log,
            ],
        )

        save.click(
            js=ui_js.save_image(),
            show_progress=False,
            **save_kwargs,
        )

        save_zip.click(
            js=ui_js.save_image(zip_archive=True),
            **save_kwargs
        )


def _register_paste_buttons(tabname, res, buttons):
    paste_field_names = []
    if tabname == "txt2img":
        paste_field_names = modules.scripts.scripts_txt2img.paste_field_names
    elif tabname == "img2img":
        paste_field_names = modules.scripts.scripts_img2img.paste_field_names

    for paste_tabname, paste_button in buttons.items():
        parameters_copypaste.register_paste_params_button(parameters_copypaste.ParamBinding(
            paste_button=paste_button, tabname=paste_tabname, source_tabname="txt2img" if tabname == "txt2img" else None, source_image_component=res.gallery,
            paste_field_names=paste_field_names
        ))


def mount(tabname, outdir, toprow=None):
    """Builds the output panel for `tabname` and wires its gallery, save, generation-info and paste buttons."""

    res = OutputPanel()
    ids = ui_ids.tab(tabname)

    with gr.Column(elem_id=ids.results):
        if toprow:
            toprow.create_inline_toprow_image()

        with gr.Column(variant='panel', elem_id=ids.results_panel):
            with gr.Group(elem_id=ids.gallery_container):
                res.gallery = gr.Gallery(label='Output', show_label=False, elem_id=ids.gallery, columns=4, preview=False, allow_preview=False, height=shared.opts.gallery_height or None)

            with gr.Row(elem_id=ids.image_buttons, elem_classes="image-buttons"):
                open_folder_button, save, save_zip, buttons = _build_buttons(tabname, res)

                open_folder_button.click(
                    fn=lambda images, index: _open_folder(shared.opts.outdir_samples or outdir, images, index),
                    js=ui_js.open_folder(),
                    inputs=[
                        res.gallery,
                        open_folder_button,  # placeholder for index
                    ],
                    outputs=[],
                )

            if tabname != "extras":
                _wire_save_panel(tabname, res, save, save_zip)
            else:
                res.generation_info = gr.HTML(elem_id=ids.html_info_x)
                res.infotext = gr.HTML(elem_id=ids.html_info, elem_classes="infotext")
                res.html_log = gr.HTML(elem_id=ids.html_log)

            _register_paste_buttons(tabname, res, buttons)

    return res
