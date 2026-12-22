"""PNG Info tab: reads generation parameters from an uploaded image and sends them to other tabs."""

import gradio as gr

from modules import pnginfo, ui_paste_params
from modules.call_queue import wrap_gradio_call_no_job
from modules.ui_components import ResizeHandleRow


def create_ui():
    """Builds the PNG Info tab and returns its Blocks."""

    with gr.Blocks(analytics_enabled=False) as pnginfo_interface:
        with ResizeHandleRow(equal_height=False):
            with gr.Column(variant='panel'):
                image = gr.Image(elem_id="pnginfo_image", label="Source", sources=["upload"], interactive=True, type="pil", height=768)

            with gr.Column(variant='panel'):
                html = gr.HTML()
                generation_info = gr.Textbox(visible=False, elem_id="pnginfo_generation_info")
                html2 = gr.HTML()
                with gr.Row():
                    buttons = ui_paste_params.create_buttons(["txt2img", "img2img", "inpaint", "extras"])

                for tabname, button in buttons.items():
                    ui_paste_params.register_paste_params_button(ui_paste_params.ParamBinding(
                        paste_button=button, tabname=tabname, source_text_component=generation_info, source_image_component=image,
                    ))

        image.change(
            fn=wrap_gradio_call_no_job(pnginfo.run_pnginfo),
            inputs=[image],
            outputs=[html, generation_info, html2],
        )

    return pnginfo_interface
