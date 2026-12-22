"""Builds and wires the txt2img tab's controls."""

import gradio as gr

from modules import processing, scripts, sd_samplers, sd_schedulers, shared, ui_generation_tab, ui_ids, ui_js, ui_prompt_tokens
import modules.ui_paste_params as parameters_copypaste
from modules.call_queue import wrap_gradio_gpu_call
from modules.shared import opts
from modules.ui_common import create_refresh_button
from modules.ui_components import FormGroup, FormHTML, FormRow, InputAccordion, ToolButton, HIDDEN_CLASS, hidden_update
from modules.ui_constants import switch_values_symbol
from modules.ui_generation_tab import create_override_settings_dropdown
from modules.ui_paste_params import PasteField


def calc_resolution_hires(enable, width, height, hr_scale, hr_resize_x, hr_resize_y):
    if not enable:
        return ""

    p = processing.StableDiffusionProcessingTxt2Img(width=width, height=height, enable_hr=True, hr_scale=hr_scale, hr_resize_x=hr_resize_x, hr_resize_y=hr_resize_y)
    p.calculate_target_resolution()

    return f"from <span class='resolution'>{p.width}x{p.height}</span> to <span class='resolution'>{p.hr_resize_x or p.hr_upscale_to_x}x{p.hr_resize_y or p.hr_upscale_to_y}</span>"


def build_txt2img_category(tab, category):
    import modules.sd_models

    comps = tab.components

    if category == "dimensions":
        with FormRow():
            with gr.Column(elem_id="txt2img_column_size", scale=4):
                txt2img_ids = ui_ids.tab("txt2img")
                width = gr.Slider(minimum=64, maximum=1024, step=8, label="Width", value=512, elem_id=txt2img_ids.width)
                height = gr.Slider(minimum=64, maximum=1024, step=8, label="Height", value=512, elem_id=txt2img_ids.height)
                comps.update(width=width, height=height)

            with gr.Column(elem_id="txt2img_dimensions_row", scale=1, elem_classes="dimensions-tools"):
                res_switch_btn = ToolButton(value=switch_values_symbol, elem_id="txt2img_res_switch_btn", tooltip="Switch width/height")
                comps["res_switch_btn"] = res_switch_btn

            if opts.dimensions_and_batch_together:
                with gr.Column(elem_id="txt2img_column_batch"):
                    batch_count = gr.Slider(minimum=1, step=1, label='Batch count', value=1, elem_id="txt2img_batch_count")
                    batch_size = gr.Slider(minimum=1, maximum=8, step=1, label='Batch size', value=1, elem_id="txt2img_batch_size")
                    comps.update(batch_count=batch_count, batch_size=batch_size)

    elif category == "cfg":
        with gr.Row():
            cfg_scale = gr.Slider(minimum=1.0, maximum=30.0, step=.5, label='CFG Scale', value=7.0, elem_id="txt2img_cfg_scale")
            comps["cfg_scale"] = cfg_scale

    elif category == "checkboxes":
        with FormRow(elem_classes="checkboxes-row", variant="compact"):
            pass

    elif category == "accordions":
        with gr.Row(elem_id="txt2img_accordions", elem_classes="accordions"):
            with InputAccordion(False, label="Hires. fix", elem_id="txt2img_hr") as enable_hr:
                with enable_hr.extra():
                    hr_final_resolution = FormHTML(value="", elem_id="txtimg_hr_finalres", label="Upscaled resolution", interactive=False, min_width=0)

                with FormRow(elem_id="txt2img_hires_fix_row1", variant="compact"):
                    hr_upscaler = gr.Dropdown(label="Upscaler", elem_id="txt2img_hr_upscaler", choices=[*shared.latent_upscale_modes, *[x.name for x in shared.sd_upscalers]], value=shared.latent_upscale_default_mode)
                    hr_second_pass_steps = gr.Slider(minimum=0, maximum=30, step=1, label='Hires steps', value=5, elem_id="txt2img_hires_steps")
                    denoising_strength = gr.Slider(minimum=0, maximum=1, step=.05, label='Denoising strength', value=.3, elem_id="txt2img_denoising_strength")

                with FormRow(elem_id="txt2img_hires_fix_row2", variant="compact"):
                    hr_scale = gr.Slider(minimum=1.0, maximum=4.0, step=.05, label="Upscale by", value=2.0, elem_id="txt2img_hr_scale")
                    hr_resize_x = gr.Slider(minimum=0, maximum=2048, step=8, label="Resize width to", value=0, elem_id="txt2img_hr_resize_x")
                    hr_resize_y = gr.Slider(minimum=0, maximum=2048, step=8, label="Resize height to", value=0, elem_id="txt2img_hr_resize_y")

                with FormRow(elem_id="txt2img_hires_fix_row3", variant="compact", elem_classes=[] if opts.hires_fix_show_sampler else [HIDDEN_CLASS]) as hr_sampler_container:
                    hr_checkpoint_name = gr.Dropdown(label='Checkpoint', elem_id="hr_checkpoint", choices=["Use same checkpoint"] + modules.sd_models.checkpoint_tiles(use_short=True), value="Use same checkpoint")
                    create_refresh_button(hr_checkpoint_name, modules.sd_models.list_models, lambda: {"choices": ["Use same checkpoint"] + modules.sd_models.checkpoint_tiles(use_short=True)}, "hr_checkpoint_refresh")

                    hr_sampler_name = gr.Dropdown(label='Hires sampling method', elem_id="hr_sampler", choices=["Use same sampler"] + sd_samplers.visible_sampler_names(), value="Use same sampler")
                    hr_scheduler = gr.Dropdown(label='Hires schedule type', elem_id="hr_scheduler", choices=["Use same scheduler"] + [x.label for x in sd_schedulers.schedulers], value="Use same scheduler")

                with FormRow(elem_id="txt2img_hires_fix_row4", variant="compact", elem_classes=[] if opts.hires_fix_show_prompts else [HIDDEN_CLASS]) as hr_prompts_container:
                    with gr.Column(scale=80):
                        with gr.Row():
                            hr_prompt = gr.Textbox(label="Hires prompt", elem_id="hires_prompt", show_label=False, lines=3, placeholder="Prompt for hires fix pass.\nLeave empty to use the same prompt as in first pass.", elem_classes=["prompt"])
                    with gr.Column(scale=80):
                        with gr.Row():
                            hr_negative_prompt = gr.Textbox(label="Hires negative prompt", elem_id="hires_neg_prompt", show_label=False, lines=2, placeholder="Negative prompt for hires fix pass.\nLeave empty to use the same negative prompt as in first pass.", elem_classes=["prompt"])

            comps.update(
                enable_hr=enable_hr,
                hr_final_resolution=hr_final_resolution,
                hr_upscaler=hr_upscaler,
                hr_second_pass_steps=hr_second_pass_steps,
                denoising_strength=denoising_strength,
                hr_scale=hr_scale,
                hr_resize_x=hr_resize_x,
                hr_resize_y=hr_resize_y,
                hr_sampler_container=hr_sampler_container,
                hr_checkpoint_name=hr_checkpoint_name,
                hr_sampler_name=hr_sampler_name,
                hr_scheduler=hr_scheduler,
                hr_prompts_container=hr_prompts_container,
                hr_prompt=hr_prompt,
                hr_negative_prompt=hr_negative_prompt,
            )

            scripts.scripts_txt2img.setup_ui_for_section(category)

    elif category == "batch":
        if not opts.dimensions_and_batch_together:
            with FormRow(elem_id="txt2img_column_batch"):
                batch_count = gr.Slider(minimum=1, step=1, label='Batch count', value=1, elem_id="txt2img_batch_count")
                batch_size = gr.Slider(minimum=1, maximum=8, step=1, label='Batch size', value=1, elem_id="txt2img_batch_size")
                comps.update(batch_count=batch_count, batch_size=batch_size)

    elif category == "override_settings":
        with FormRow(elem_id="txt2img_override_settings_row") as row:
            override_settings = create_override_settings_dropdown('txt2img', row)
            comps["override_settings"] = override_settings

    elif category == "scripts":
        with FormGroup(elem_id="txt2img_script_container"):
            custom_inputs = scripts.scripts_txt2img.setup_ui()
            comps["custom_inputs"] = custom_inputs


def wire_txt2img(tab):
    import modules.txt2img

    toprow = tab.toprow
    dummy_component = tab.dummy_component
    comps = tab.components
    output_panel = tab.output_panel

    enable_hr = comps["enable_hr"]
    width = comps["width"]
    height = comps["height"]
    hr_scale = comps["hr_scale"]
    hr_resize_x = comps["hr_resize_x"]
    hr_resize_y = comps["hr_resize_y"]
    hr_final_resolution = comps["hr_final_resolution"]
    batch_count = comps["batch_count"]
    batch_size = comps["batch_size"]
    cfg_scale = comps["cfg_scale"]
    denoising_strength = comps["denoising_strength"]
    hr_upscaler = comps["hr_upscaler"]
    hr_second_pass_steps = comps["hr_second_pass_steps"]
    hr_checkpoint_name = comps["hr_checkpoint_name"]
    hr_sampler_name = comps["hr_sampler_name"]
    hr_scheduler = comps["hr_scheduler"]
    hr_prompt = comps["hr_prompt"]
    hr_negative_prompt = comps["hr_negative_prompt"]
    hr_sampler_container = comps["hr_sampler_container"]
    hr_prompts_container = comps["hr_prompts_container"]
    override_settings = comps["override_settings"]
    custom_inputs = comps["custom_inputs"]
    res_switch_btn = comps["res_switch_btn"]

    hr_resolution_preview_inputs = [enable_hr, width, height, hr_scale, hr_resize_x, hr_resize_y]

    for component in hr_resolution_preview_inputs:
        event = component.release if isinstance(component, gr.Slider) else component.change

        event(
            fn=calc_resolution_hires,
            inputs=hr_resolution_preview_inputs,
            outputs=[hr_final_resolution],
            show_progress=False,
        )
        event(
            None,
            js=ui_js.on_calc_resolution_hires(),
            inputs=hr_resolution_preview_inputs,
            outputs=[],
            show_progress=False,
        )

    txt2img_inputs = [
        dummy_component,
        toprow.prompt,
        toprow.negative_prompt,
        toprow.ui_styles.dropdown,
        batch_count,
        batch_size,
        cfg_scale,
        height,
        width,
        enable_hr,
        denoising_strength,
        hr_scale,
        hr_upscaler,
        hr_second_pass_steps,
        hr_resize_x,
        hr_resize_y,
        hr_checkpoint_name,
        hr_sampler_name,
        hr_scheduler,
        hr_prompt,
        hr_negative_prompt,
        override_settings,
    ] + custom_inputs

    txt2img_outputs = output_panel.outputs()

    txt2img_args = dict(
        fn=wrap_gradio_gpu_call(modules.txt2img.txt2img, extra_outputs=[None, '', '']),
        js=ui_js.submit(),
        inputs=txt2img_inputs,
        outputs=txt2img_outputs,
        show_progress=False,
    )

    toprow.prompt.submit(**txt2img_args)
    toprow.submit.click(**txt2img_args)

    output_panel.button_upscale.click(
        fn=wrap_gradio_gpu_call(modules.txt2img.txt2img_upscale, extra_outputs=[None, '', '']),
        js=ui_js.submit_txt2img_upscale(),
        inputs=txt2img_inputs[0:1] + [output_panel.gallery, dummy_component, output_panel.generation_info] + txt2img_inputs[1:],
        outputs=txt2img_outputs,
        show_progress=False,
    )

    res_switch_btn.click(fn=None, js=ui_js.switch_width_height("txt2img"), inputs=None, outputs=None, show_progress=False)

    ui_generation_tab.wire_restore_progress(tab)

    txt2img_paste_fields = [
        PasteField(toprow.prompt, "Prompt", api="prompt"),
        PasteField(toprow.negative_prompt, "Negative prompt", api="negative_prompt"),
        PasteField(cfg_scale, "CFG scale", api="cfg_scale"),
        PasteField(width, "Size-1", api="width"),
        PasteField(height, "Size-2", api="height"),
        PasteField(batch_size, "Batch size", api="batch_size"),
        PasteField(toprow.ui_styles.dropdown, lambda d: d["Styles array"] if isinstance(d.get("Styles array"), list) else gr.update(), api="styles"),
        PasteField(denoising_strength, "Denoising strength", api="denoising_strength"),
        PasteField(enable_hr, lambda d: "Denoising strength" in d and ("Hires upscale" in d or "Hires upscaler" in d or "Hires resize-1" in d), api="enable_hr"),
        PasteField(hr_scale, "Hires upscale", api="hr_scale"),
        PasteField(hr_upscaler, "Hires upscaler", api="hr_upscaler"),
        PasteField(hr_second_pass_steps, "Hires steps", api="hr_second_pass_steps"),
        PasteField(hr_resize_x, "Hires resize-1", api="hr_resize_x"),
        PasteField(hr_resize_y, "Hires resize-2", api="hr_resize_y"),
        PasteField(hr_checkpoint_name, "Hires checkpoint", api="hr_checkpoint_name"),
        PasteField(hr_sampler_name, sd_samplers.get_hr_sampler_from_infotext, api="hr_sampler_name"),
        PasteField(hr_scheduler, sd_samplers.get_hr_scheduler_from_infotext, api="hr_scheduler"),
        PasteField(hr_sampler_container, lambda d: hidden_update(True, hr_sampler_container) if d.get("Hires sampler", "Use same sampler") != "Use same sampler" or d.get("Hires checkpoint", "Use same checkpoint") != "Use same checkpoint" or d.get("Hires schedule type", "Use same scheduler") != "Use same scheduler" else gr.update()),
        PasteField(hr_prompt, "Hires prompt", api="hr_prompt"),
        PasteField(hr_negative_prompt, "Hires negative prompt", api="hr_negative_prompt"),
        PasteField(hr_prompts_container, lambda d: hidden_update(True, hr_prompts_container) if d.get("Hires prompt", "") != "" or d.get("Hires negative prompt", "") != "" else gr.update()),
        *scripts.scripts_txt2img.infotext_fields
    ]
    parameters_copypaste.add_paste_fields("txt2img", None, txt2img_paste_fields, override_settings)
    parameters_copypaste.register_paste_params_button(parameters_copypaste.ParamBinding(
        paste_button=toprow.paste, tabname="txt2img", source_text_component=toprow.prompt, source_image_component=None,
    ))

    steps = scripts.scripts_txt2img.script('Sampler').steps

    txt2img_preview_params = [
        toprow.prompt,
        toprow.negative_prompt,
        steps,
        scripts.scripts_txt2img.script('Sampler').sampler_name,
        cfg_scale,
        scripts.scripts_txt2img.script('Seed').seed,
        width,
        height,
    ]

    ui_prompt_tokens.wire_token_counters(tab, steps)

    return {
        "paste_fields": txt2img_paste_fields,
        "preview_params": txt2img_preview_params,
    }
