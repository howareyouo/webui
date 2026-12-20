"""Builds and wires the img2img tab's controls."""

import gradio as gr
import numpy as np

from modules import scripts, shared, ui_generation_tab, ui_ids, ui_js, ui_prompt_tokens
import modules.ui_paste_params as parameters_copypaste
from modules.call_queue import wrap_gradio_gpu_call
from modules.shared import opts
from modules.ui_components import FormGroup, FormHTML, FormRow, ToolButton
from modules.ui_constants import detect_image_size_symbol, switch_values_symbol
from modules.ui_generation_tab import create_override_settings_dropdown
from modules.ui_interrogate import interrogate, interrogate_deepbooru, process_interrogate


def resize_from_to_html(width, height, scale_by):
    target_width = int(width * scale_by)
    target_height = int(height * scale_by)

    if not target_width or not target_height:
        return "no image selected"

    return f"resize: from <span class='resolution'>{width}x{height}</span> to <span class='resolution'>{target_width}x{target_height}</span>"


def build_img2img_category(tab, category):
    comps = tab.components

    if category == "image":
        copy_image_buttons = []
        copy_image_destinations = {}

        def add_copy_image_controls(tab_name, elem):
            with gr.Row(variant="compact", elem_id=f"img2img_copy_to_{tab_name}"):
                gr.HTML("Copy image to: ", elem_id=f"img2img_label_copy_to_{tab_name}")

                for title, name in zip(['img2img', 'sketch', 'inpaint', 'inpaint sketch'], ['img2img', 'sketch', 'inpaint', 'inpaint_sketch']):
                    if name == tab_name:
                        gr.Button(title, interactive=False)
                        copy_image_destinations[name] = elem
                        continue

                    button = gr.Button(title)
                    copy_image_buttons.append((button, name, elem))

        with gr.Tabs(elem_id=ui_ids.tab("img2img").img2img_mode):
            img2img_selected_tab = gr.Number(value=0, visible=False)

            with gr.TabItem('img2img', id='img2img', elem_id="img2img_img2img_tab") as tab_img2img:
                init_img = gr.Image(label="Image for img2img", elem_id="img2img_image", show_label=False, source="upload", interactive=True, type="pil", tool="editor", image_mode="RGBA", height=opts.img2img_editor_height)
                add_copy_image_controls('img2img', init_img)

            with gr.TabItem('Sketch', id='img2img_sketch', elem_id="img2img_img2img_sketch_tab") as tab_sketch:
                sketch = gr.Image(label="Image for img2img", elem_id="img2img_sketch", show_label=False, source="upload", interactive=True, type="pil", tool="color-sketch", image_mode="RGB", height=opts.img2img_editor_height, brush_color=opts.img2img_sketch_default_brush_color)
                add_copy_image_controls('sketch', sketch)

            with gr.TabItem('Inpaint', id='inpaint', elem_id="img2img_inpaint_tab") as tab_inpaint:
                init_img_with_mask = gr.Image(label="Image for inpainting with mask", show_label=False, elem_id="img2maskimg", source="upload", interactive=True, type="pil", tool="sketch", image_mode="RGBA", height=opts.img2img_editor_height, brush_color=opts.img2img_inpaint_mask_brush_color)
                add_copy_image_controls('inpaint', init_img_with_mask)

            with gr.TabItem('Inpaint sketch', id='inpaint_sketch', elem_id="img2img_inpaint_sketch_tab") as tab_inpaint_color:
                inpaint_color_sketch = gr.Image(label="Color sketch inpainting", show_label=False, elem_id="inpaint_sketch", source="upload", interactive=True, type="pil", tool="color-sketch", image_mode="RGB", height=opts.img2img_editor_height, brush_color=opts.img2img_inpaint_sketch_default_brush_color)
                inpaint_color_sketch_orig = gr.State(None)
                add_copy_image_controls('inpaint_sketch', inpaint_color_sketch)

                def update_orig(image, state):
                    if image is not None:
                        same_size = state is not None and state.size == image.size
                        has_exact_match = np.any(np.all(np.array(image) == np.array(state), axis=-1))
                        edited = same_size and has_exact_match
                        return image if not edited or state is None else state

                inpaint_color_sketch.change(update_orig, [inpaint_color_sketch, inpaint_color_sketch_orig], inpaint_color_sketch_orig)

            with gr.TabItem('Inpaint upload', id='inpaint_upload', elem_id="img2img_inpaint_upload_tab") as tab_inpaint_upload:
                init_img_inpaint = gr.Image(label="Image for img2img", show_label=False, source="upload", interactive=True, type="pil", elem_id="img_inpaint_base")
                init_mask_inpaint = gr.Image(label="Mask", source="upload", interactive=True, type="pil", image_mode="RGBA", elem_id="img_inpaint_mask")

            with gr.TabItem('Batch', id='batch', elem_id="img2img_batch_tab") as tab_batch:
                with gr.Tabs(elem_id="img2img_batch_source"):
                    img2img_batch_source_type = gr.Textbox(visible=False, value="upload")
                    with gr.TabItem('Upload', id='batch_upload', elem_id="img2img_batch_upload_tab") as tab_batch_upload:
                        img2img_batch_upload = gr.Files(label="Files", interactive=True, elem_id="img2img_batch_upload")
                    with gr.TabItem('From directory', id='batch_from_dir', elem_id="img2img_batch_from_dir_tab") as tab_batch_from_dir:
                        hidden = '<br>Disabled when launched with --hide-ui-dir-config.' if shared.cmd_opts.hide_ui_dir_config else ''
                        gr.HTML(
                            "<p style='padding-bottom: 1em;' class=\"text-gray-500\">Process images in a directory on the same machine where the server is running." +
                            "<br>Use an empty output directory to save pictures normally instead of writing to the output directory." +
                            f"<br>Add inpaint batch mask directory to enable inpaint batch processing."
                            f"{hidden}</p>"
                        )
                        img2img_batch_input_dir = gr.Textbox(label="Input directory", **shared.hide_dirs, elem_id="img2img_batch_input_dir")
                        img2img_batch_output_dir = gr.Textbox(label="Output directory", **shared.hide_dirs, elem_id="img2img_batch_output_dir")
                        img2img_batch_inpaint_mask_dir = gr.Textbox(label="Inpaint batch mask directory (required for inpaint batch processing only)", **shared.hide_dirs, elem_id="img2img_batch_inpaint_mask_dir")
                tab_batch_upload.select(fn=lambda: "upload", inputs=[], outputs=[img2img_batch_source_type])
                tab_batch_from_dir.select(fn=lambda: "from dir", inputs=[], outputs=[img2img_batch_source_type])
                with gr.Accordion("PNG info", open=False):
                    img2img_batch_use_png_info = gr.Checkbox(label="Append png info to prompts", elem_id="img2img_batch_use_png_info")
                    img2img_batch_png_info_dir = gr.Textbox(label="PNG info directory", **shared.hide_dirs, placeholder="Leave empty to use input directory", elem_id="img2img_batch_png_info_dir")
                    img2img_batch_png_info_props = gr.CheckboxGroup(["Prompt", "Negative prompt", "Seed", "CFG scale", "Sampler", "Steps", "Model hash"], label="Parameters to take from png info", info="Prompts from png info will be appended to prompts set in ui.")

            img2img_tabs = [tab_img2img, tab_sketch, tab_inpaint, tab_inpaint_color, tab_inpaint_upload, tab_batch]

            for i, tab_item in enumerate(img2img_tabs):
                tab_item.select(fn=lambda tabnum=i: tabnum, inputs=[], outputs=[img2img_selected_tab])

        def copy_image(img):
            if isinstance(img, dict) and 'image' in img:
                return img['image']

            return img

        for button, name, elem in copy_image_buttons:
            button.click(
                fn=copy_image,
                inputs=[elem],
                outputs=[copy_image_destinations[name]],
            )
            button.click(
                fn=lambda: None,
                _js=ui_js.switch_to(name),
                inputs=[],
                outputs=[],
            )

        with FormRow():
            resize_mode = gr.Radio(label="Resize mode", elem_id="resize_mode", choices=["Just resize", "Crop and resize", "Resize and fill", "Just resize (latent upscale)"], type="index", value="Just resize")

        comps.update(
            img2img_selected_tab=img2img_selected_tab,
            img2img_tabs=img2img_tabs,
            init_img=init_img,
            sketch=sketch,
            init_img_with_mask=init_img_with_mask,
            inpaint_color_sketch=inpaint_color_sketch,
            inpaint_color_sketch_orig=inpaint_color_sketch_orig,
            init_img_inpaint=init_img_inpaint,
            init_mask_inpaint=init_mask_inpaint,
            img2img_batch_source_type=img2img_batch_source_type,
            img2img_batch_upload=img2img_batch_upload,
            img2img_batch_input_dir=img2img_batch_input_dir,
            img2img_batch_output_dir=img2img_batch_output_dir,
            img2img_batch_inpaint_mask_dir=img2img_batch_inpaint_mask_dir,
            img2img_batch_use_png_info=img2img_batch_use_png_info,
            img2img_batch_png_info_dir=img2img_batch_png_info_dir,
            img2img_batch_png_info_props=img2img_batch_png_info_props,
            resize_mode=resize_mode,
        )

    elif category == "dimensions":
        with FormRow():
            with gr.Column(elem_id="img2img_column_size", scale=4):
                selected_scale_tab = gr.Number(value=0, visible=False)

                with gr.Tabs(elem_id="img2img_tabs_resize"):
                    with gr.Tab(label="Resize to", id="to", elem_id="img2img_tab_resize_to") as tab_scale_to:
                        with FormRow():
                            with gr.Column(elem_id="img2img_column_size", scale=4):
                                img2img_ids = ui_ids.tab("img2img")
                                width = gr.Slider(minimum=64, maximum=2048, step=8, label="Width", value=512, elem_id=img2img_ids.width)
                                height = gr.Slider(minimum=64, maximum=2048, step=8, label="Height", value=512, elem_id=img2img_ids.height)
                            with gr.Column(elem_id="img2img_dimensions_row", scale=1, elem_classes="dimensions-tools"):
                                res_switch_btn = ToolButton(value=switch_values_symbol, elem_id="img2img_res_switch_btn", tooltip="Switch width/height")
                                detect_image_size_btn = ToolButton(value=detect_image_size_symbol, elem_id="img2img_detect_image_size_btn", tooltip="Auto detect size from img2img")

                    with gr.Tab(label="Resize by", id="by", elem_id="img2img_tab_resize_by") as tab_scale_by:
                        scale_by = gr.Slider(minimum=.05, maximum=4.0, step=.05, label="Scale", value=1.0, elem_id="img2img_scale")

                        with FormRow():
                            scale_by_html = FormHTML(resize_from_to_html(0, 0, 0.0), elem_id="img2img_scale_resolution_preview")
                            gr.Slider(label="Unused", elem_id="img2img_unused_scale_by_slider")
                            button_update_resize_to = gr.Button(visible=False, elem_id=ui_ids.tab("img2img").update_resize_to)

                    on_change_args = dict(
                        fn=resize_from_to_html,
                        _js=ui_js.current_img2img_source_resolution(),
                        inputs=[tab.dummy_component, tab.dummy_component, scale_by],
                        outputs=scale_by_html,
                        show_progress=False,
                    )

                    scale_by.release(**on_change_args)
                    button_update_resize_to.click(**on_change_args)

            tab_scale_to.select(fn=lambda: 0, inputs=[], outputs=[selected_scale_tab])
            tab_scale_by.select(fn=lambda: 1, inputs=[], outputs=[selected_scale_tab])

            if opts.dimensions_and_batch_together:
                with gr.Column(elem_id="img2img_column_batch"):
                    batch_count = gr.Slider(minimum=1, step=1, label='Batch count', value=1, elem_id="img2img_batch_count")
                    batch_size = gr.Slider(minimum=1, maximum=8, step=1, label='Batch size', value=1, elem_id="img2img_batch_size")
                    comps.update(batch_count=batch_count, batch_size=batch_size)

        comps.update(
            selected_scale_tab=selected_scale_tab,
            tab_scale_to=tab_scale_to,
            tab_scale_by=tab_scale_by,
            width=width,
            height=height,
            res_switch_btn=res_switch_btn,
            detect_image_size_btn=detect_image_size_btn,
            scale_by=scale_by,
            scale_by_html=scale_by_html,
            button_update_resize_to=button_update_resize_to,
        )

    elif category == "denoising":
        denoising_strength = gr.Slider(minimum=.0, maximum=1.0, step=.01, label='Denoising strength', value=.75, elem_id="img2img_denoising_strength")
        comps["denoising_strength"] = denoising_strength

    elif category == "cfg":
        with gr.Row():
            cfg_scale = gr.Slider(minimum=1.0, maximum=30.0, step=.5, label='CFG Scale', value=7.0, elem_id="img2img_cfg_scale")
            image_cfg_scale = gr.Slider(minimum=0, maximum=3.0, step=.05, label='Image CFG Scale', value=1.5, elem_id="img2img_image_cfg_scale", visible=False)
            comps.update(cfg_scale=cfg_scale, image_cfg_scale=image_cfg_scale)

    elif category == "checkboxes":
        with FormRow(elem_classes="checkboxes-row", variant="compact"):
            pass

    elif category == "accordions":
        with gr.Row(elem_id="img2img_accordions", elem_classes="accordions"):
            scripts.scripts_img2img.setup_ui_for_section(category)

    elif category == "batch":
        if not opts.dimensions_and_batch_together:
            with FormRow(elem_id="img2img_column_batch"):
                batch_count = gr.Slider(minimum=1, step=1, label='Batch count', value=1, elem_id="img2img_batch_count")
                batch_size = gr.Slider(minimum=1, maximum=8, step=1, label='Batch size', value=1, elem_id="img2img_batch_size")
                comps.update(batch_count=batch_count, batch_size=batch_size)

    elif category == "override_settings":
        with FormRow(elem_id="img2img_override_settings_row") as row:
            override_settings = create_override_settings_dropdown('img2img', row)
            comps["override_settings"] = override_settings

    elif category == "scripts":
        with FormGroup(elem_id="img2img_script_container"):
            custom_inputs = scripts.scripts_img2img.setup_ui()
            comps["custom_inputs"] = custom_inputs

    elif category == "inpaint":
        with FormGroup(elem_id="inpaint_controls", visible=False) as inpaint_controls:
            with FormRow():
                mask_blur = gr.Slider(label='Mask blur', minimum=0, maximum=64, step=1, value=4, elem_id="img2img_mask_blur")
                mask_alpha = gr.Slider(label="Mask transparency", visible=False, elem_id="img2img_mask_alpha")

            with FormRow():
                inpainting_mask_invert = gr.Radio(label='Mask mode', choices=['Inpaint masked', 'Inpaint not masked'], value='Inpaint masked', type="index", elem_id="img2img_mask_mode")

            with FormRow():
                inpainting_fill = gr.Radio(label='Masked content', choices=['fill', 'original', 'latent noise', 'latent nothing'], value='original', type="index", elem_id="img2img_inpainting_fill")

            with FormRow():
                with gr.Column():
                    inpaint_full_res = gr.Radio(label="Inpaint area", choices=["Whole picture", "Only masked"], type="index", value="Whole picture", elem_id="img2img_inpaint_full_res")

                with gr.Column(scale=4):
                    inpaint_full_res_padding = gr.Slider(label='Only masked padding, pixels', minimum=0, maximum=256, step=4, value=32, elem_id="img2img_inpaint_full_res_padding")

        comps.update(
            inpaint_controls=inpaint_controls,
            mask_blur=mask_blur,
            mask_alpha=mask_alpha,
            inpainting_mask_invert=inpainting_mask_invert,
            inpainting_fill=inpainting_fill,
            inpaint_full_res=inpaint_full_res,
            inpaint_full_res_padding=inpaint_full_res_padding,
        )


def wire_img2img(tab):
    import modules.img2img

    toprow = tab.toprow
    dummy_component = tab.dummy_component
    comps = tab.components
    output_panel = tab.output_panel

    init_img = comps["init_img"]
    sketch = comps["sketch"]
    init_img_with_mask = comps["init_img_with_mask"]
    inpaint_color_sketch = comps["inpaint_color_sketch"]
    inpaint_color_sketch_orig = comps["inpaint_color_sketch_orig"]
    init_img_inpaint = comps["init_img_inpaint"]
    init_mask_inpaint = comps["init_mask_inpaint"]
    img2img_batch_source_type = comps["img2img_batch_source_type"]
    img2img_batch_upload = comps["img2img_batch_upload"]
    img2img_batch_input_dir = comps["img2img_batch_input_dir"]
    img2img_batch_output_dir = comps["img2img_batch_output_dir"]
    img2img_batch_inpaint_mask_dir = comps["img2img_batch_inpaint_mask_dir"]
    img2img_batch_use_png_info = comps["img2img_batch_use_png_info"]
    img2img_batch_png_info_dir = comps["img2img_batch_png_info_dir"]
    img2img_batch_png_info_props = comps["img2img_batch_png_info_props"]
    img2img_tabs = comps["img2img_tabs"]
    inpaint_controls = comps["inpaint_controls"]
    mask_alpha = comps["mask_alpha"]
    mask_blur = comps["mask_blur"]
    inpainting_mask_invert = comps["inpainting_mask_invert"]
    inpainting_fill = comps["inpainting_fill"]
    inpaint_full_res = comps["inpaint_full_res"]
    inpaint_full_res_padding = comps["inpaint_full_res_padding"]
    resize_mode = comps["resize_mode"]
    batch_count = comps["batch_count"]
    batch_size = comps["batch_size"]
    cfg_scale = comps["cfg_scale"]
    image_cfg_scale = comps["image_cfg_scale"]
    denoising_strength = comps["denoising_strength"]
    selected_scale_tab = comps["selected_scale_tab"]
    height = comps["height"]
    width = comps["width"]
    scale_by = comps["scale_by"]
    override_settings = comps["override_settings"]
    custom_inputs = comps["custom_inputs"]
    res_switch_btn = comps["res_switch_btn"]
    detect_image_size_btn = comps["detect_image_size_btn"]

    # the code below is meant to update the resolution label after the image in the image selection UI has changed.
    # as it is now the event keeps firing continuously for inpaint edits, which ruins the page with constant requests.
    # I assume this must be a gradio bug and for now we'll just do it for non-inpaint inputs.
    for component in [init_img, sketch]:
        component.change(fn=lambda: None, _js=ui_js.update_img2img_resize_to_text_after_changing_image(), inputs=[], outputs=[], show_progress=False)

    def select_img2img_tab(tab_index):
        return gr.update(visible=tab_index in [2, 3, 4]), gr.update(visible=tab_index == 3),

    for i, elem in enumerate(img2img_tabs):
        elem.select(
            fn=lambda tabnum=i: select_img2img_tab(tabnum),
            inputs=[],
            outputs=[inpaint_controls, mask_alpha],
        )

    img2img_outputs = output_panel.outputs()

    img2img_args = dict(
        fn=wrap_gradio_gpu_call(modules.img2img.img2img, extra_outputs=[None, '', '']),
        _js=ui_js.submit_img2img(),
        inputs=[
            dummy_component,
            dummy_component,
            toprow.prompt,
            toprow.negative_prompt,
            toprow.ui_styles.dropdown,
            init_img,
            sketch,
            init_img_with_mask,
            inpaint_color_sketch,
            inpaint_color_sketch_orig,
            init_img_inpaint,
            init_mask_inpaint,
            mask_blur,
            mask_alpha,
            inpainting_fill,
            batch_count,
            batch_size,
            cfg_scale,
            image_cfg_scale,
            denoising_strength,
            selected_scale_tab,
            height,
            width,
            scale_by,
            resize_mode,
            inpaint_full_res,
            inpaint_full_res_padding,
            inpainting_mask_invert,
            img2img_batch_input_dir,
            img2img_batch_output_dir,
            img2img_batch_inpaint_mask_dir,
            override_settings,
            img2img_batch_use_png_info,
            img2img_batch_png_info_props,
            img2img_batch_png_info_dir,
            img2img_batch_source_type,
            img2img_batch_upload,
        ] + custom_inputs,
        outputs=img2img_outputs,
        show_progress=False,
    )

    interrogate_args = dict(
        _js=ui_js.get_img2img_tab_index(),
        inputs=[
            dummy_component,
            img2img_batch_input_dir,
            img2img_batch_output_dir,
            init_img,
            sketch,
            init_img_with_mask,
            inpaint_color_sketch,
            init_img_inpaint,
        ],
        outputs=[toprow.prompt, dummy_component],
    )

    toprow.prompt.submit(**img2img_args)
    toprow.submit.click(**img2img_args)

    res_switch_btn.click(fn=None, _js=ui_js.switch_width_height("img2img"), inputs=None, outputs=None, show_progress=False)

    detect_image_size_btn.click(
        fn=lambda w, h, _: (w or gr.update(), h or gr.update()),
        _js=ui_js.current_img2img_source_resolution(),
        inputs=[dummy_component, dummy_component, dummy_component],
        outputs=[width, height],
        show_progress=False,
    )

    ui_generation_tab.wire_restore_progress(tab)

    toprow.button_interrogate.click(
        fn=lambda *args: process_interrogate(interrogate, *args),
        **interrogate_args,
    )

    toprow.button_deepbooru.click(
        fn=lambda *args: process_interrogate(interrogate_deepbooru, *args),
        **interrogate_args,
    )

    steps = scripts.scripts_img2img.script('Sampler').steps

    ui_prompt_tokens.wire_token_counters(tab, steps)

    img2img_paste_fields = [
        (toprow.prompt, "Prompt"),
        (toprow.negative_prompt, "Negative prompt"),
        (cfg_scale, "CFG scale"),
        (image_cfg_scale, "Image CFG scale"),
        (width, "Size-1"),
        (height, "Size-2"),
        (batch_size, "Batch size"),
        (toprow.ui_styles.dropdown, lambda d: d["Styles array"] if isinstance(d.get("Styles array"), list) else gr.update()),
        (denoising_strength, "Denoising strength"),
        (mask_blur, "Mask blur"),
        (inpainting_mask_invert, 'Mask mode'),
        (inpainting_fill, 'Masked content'),
        (inpaint_full_res, 'Inpaint area'),
        (inpaint_full_res_padding, 'Masked area padding'),
        *scripts.scripts_img2img.infotext_fields
    ]
    parameters_copypaste.add_paste_fields("img2img", init_img, img2img_paste_fields, override_settings)
    parameters_copypaste.add_paste_fields("inpaint", init_img_with_mask, img2img_paste_fields, override_settings)
    parameters_copypaste.register_paste_params_button(parameters_copypaste.ParamBinding(
        paste_button=toprow.paste, tabname="img2img", source_text_component=toprow.prompt, source_image_component=None,
    ))

    return {"image_cfg_scale": image_cfg_scale, "paste_fields": img2img_paste_fields}
