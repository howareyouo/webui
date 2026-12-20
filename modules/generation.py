"""The lifecycle of a generation request, shared by the txt2img/img2img tabs and the REST API."""

from contextlib import closing
from dataclasses import dataclass

import modules.shared as shared
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter



def _processing():
    from modules import processing

    return processing


_OUTDIR_OPTIONS = {
    "txt2img": ("outdir_txt2img_samples", "outdir_txt2img_grids"),
    "img2img": ("outdir_img2img_samples", "outdir_img2img_grids"),
}


def get_outdirs(kind):
    """Returns the (samples, grids) output directories for a request kind, with the global directories applied."""
    samples, grids = _OUTDIR_OPTIONS[kind]
    opts = shared.opts
    return opts.outdir_samples or getattr(opts, samples), opts.outdir_grids or getattr(opts, grids)


@dataclass
class Txt2ImgRequest:
    """The named shape of one txt2img generation request, as the txt2img Tab collects it."""

    prompt: str
    negative_prompt: str
    prompt_styles: list
    n_iter: int
    batch_size: int
    cfg_scale: float
    height: int
    width: int
    enable_hr: bool
    denoising_strength: float
    hr_scale: float
    hr_upscaler: str
    hr_second_pass_steps: int
    hr_resize_x: int
    hr_resize_y: int
    hr_checkpoint_name: str
    hr_sampler_name: str
    hr_scheduler: str
    hr_prompt: str
    hr_negative_prompt: str
    override_settings_texts: list
    script_args: list
    user: str | None = None


@dataclass
class Img2ImgRequest:
    """The named shape of one img2img generation request, as the img2img Tab collects it."""

    mode: int
    prompt: str
    negative_prompt: str
    prompt_styles: list
    init_img: object
    sketch: object
    init_img_with_mask: object
    inpaint_color_sketch: object
    inpaint_color_sketch_orig: object
    init_img_inpaint: object
    init_mask_inpaint: object
    mask_blur: int
    mask_alpha: float
    inpainting_fill: int
    n_iter: int
    batch_size: int
    cfg_scale: float
    image_cfg_scale: float
    denoising_strength: float
    selected_scale_tab: int
    height: int
    width: int
    scale_by: float
    resize_mode: int
    inpaint_full_res: bool
    inpaint_full_res_padding: int
    inpainting_mask_invert: int
    img2img_batch_input_dir: str
    img2img_batch_output_dir: str
    img2img_batch_inpaint_mask_dir: str
    override_settings_texts: list
    img2img_batch_use_png_info: bool
    img2img_batch_png_info_props: list
    img2img_batch_png_info_dir: str
    img2img_batch_source_type: str
    img2img_batch_upload: list
    script_args: list
    user: str | None = None


txt2img_request_fields = (
    "prompt", "negative_prompt", "prompt_styles", "n_iter", "batch_size", "cfg_scale", "height", "width",
    "enable_hr", "denoising_strength", "hr_scale", "hr_upscaler", "hr_second_pass_steps", "hr_resize_x",
    "hr_resize_y", "hr_checkpoint_name", "hr_sampler_name", "hr_scheduler", "hr_prompt", "hr_negative_prompt",
    "override_settings_texts",
)

img2img_request_fields = (
    "mode", "prompt", "negative_prompt", "prompt_styles", "init_img", "sketch", "init_img_with_mask",
    "inpaint_color_sketch", "inpaint_color_sketch_orig", "init_img_inpaint", "init_mask_inpaint", "mask_blur",
    "mask_alpha", "inpainting_fill", "n_iter", "batch_size", "cfg_scale", "image_cfg_scale", "denoising_strength",
    "selected_scale_tab", "height", "width", "scale_by", "resize_mode", "inpaint_full_res",
    "inpaint_full_res_padding", "inpainting_mask_invert", "img2img_batch_input_dir", "img2img_batch_output_dir",
    "img2img_batch_inpaint_mask_dir", "override_settings_texts", "img2img_batch_use_png_info",
    "img2img_batch_png_info_props", "img2img_batch_png_info_dir", "img2img_batch_source_type",
    "img2img_batch_upload",
)


def txt2img_request(values, script_args, user=None):
    """Builds a Txt2ImgRequest from the positional Gradio values of the txt2img Tab."""
    return Txt2ImgRequest(**dict(zip(txt2img_request_fields, values)), script_args=script_args, user=user)


def img2img_request(values, script_args, user=None):
    """Builds an Img2ImgRequest from the positional Gradio values of the img2img Tab."""
    return Img2ImgRequest(**dict(zip(img2img_request_fields, values)), script_args=script_args, user=user)


def resolve_img2img_image(request: Img2ImgRequest):
    """Picks (image, mask) for the selected img2img mode and resolves sketch/mask blending."""
    from modules import images

    mode = request.mode

    if mode == 0:  # img2img
        image = request.init_img
        mask = None
    elif mode == 1:  # img2img sketch
        image = request.sketch
        mask = None
    elif mode == 2:  # inpaint
        image, mask = request.init_img_with_mask["image"], request.init_img_with_mask["mask"]
        mask = _processing().create_binary_mask(mask)
    elif mode == 3:  # inpaint sketch
        image = request.inpaint_color_sketch
        orig = request.inpaint_color_sketch_orig or request.inpaint_color_sketch
        pred = np.any(np.array(image) != np.array(orig), axis=-1)
        mask = Image.fromarray(pred.astype(np.uint8) * 255, "L")
        mask = ImageEnhance.Brightness(mask).enhance(1 - request.mask_alpha / 100)
        blur = ImageFilter.GaussianBlur(request.mask_blur)
        image = Image.composite(image.filter(blur), orig, mask.filter(blur))
    elif mode == 4:  # inpaint upload mask
        image = request.init_img_inpaint
        mask = request.init_mask_inpaint
    else:
        image = None
        mask = None

    return images.fix_image(image), images.fix_image(mask)


def build_txt2img_processing(request: Txt2ImgRequest, *, force_enable_hr=False, scripts=None):
    """Builds the processing object for one txt2img request; the generation seam callers cross."""
    import modules.scripts
    from modules.infotext_utils import create_override_settings_dict

    override_settings = create_override_settings_dict(request.override_settings_texts)
    enable_hr = request.enable_hr or force_enable_hr

    outpath_samples, outpath_grids = get_outdirs("txt2img")

    p = _processing().StableDiffusionProcessingTxt2Img(
        sd_model=shared.sd_model,
        outpath_samples=outpath_samples,
        outpath_grids=outpath_grids,
        prompt=request.prompt,
        styles=request.prompt_styles,
        negative_prompt=request.negative_prompt,
        batch_size=request.batch_size,
        n_iter=request.n_iter,
        cfg_scale=request.cfg_scale,
        width=request.width,
        height=request.height,
        enable_hr=enable_hr,
        denoising_strength=request.denoising_strength,
        hr_scale=request.hr_scale,
        hr_upscaler=request.hr_upscaler,
        hr_second_pass_steps=request.hr_second_pass_steps,
        hr_resize_x=request.hr_resize_x,
        hr_resize_y=request.hr_resize_y,
        hr_checkpoint_name=None if request.hr_checkpoint_name == 'Use same checkpoint' else request.hr_checkpoint_name,
        hr_sampler_name=None if request.hr_sampler_name == 'Use same sampler' else request.hr_sampler_name,
        hr_scheduler=None if request.hr_scheduler == 'Use same scheduler' else request.hr_scheduler,
        hr_prompt=request.hr_prompt,
        hr_negative_prompt=request.hr_negative_prompt,
        override_settings=override_settings,
    )

    p.scripts = scripts or modules.scripts.scripts_txt2img
    p.script_args = request.script_args
    p.user = request.user

    if shared.opts.enable_console_prompts:
        print(f"\ntxt2img: {request.prompt}", file=shared.progress_print_out)

    return p


def build_img2img_processing(request: Img2ImgRequest, *, scripts=None):
    """Builds the processing object for one img2img request; the generation seam callers cross."""
    import modules.scripts
    from modules.infotext_utils import create_override_settings_dict

    is_batch = request.mode == 5

    image, mask = resolve_img2img_image(request)

    width, height = request.width, request.height
    if request.selected_scale_tab == 1 and not is_batch:
        assert image, "Can't scale by because no image is selected"

        width = int(image.width * request.scale_by)
        height = int(image.height * request.scale_by)

    assert 0. <= request.denoising_strength <= 1., 'can only work with strength in [0.0, 1.0]'

    outpath_samples, outpath_grids = get_outdirs("img2img")

    p = _processing().StableDiffusionProcessingImg2Img(
        sd_model=shared.sd_model,
        outpath_samples=outpath_samples,
        outpath_grids=outpath_grids,
        prompt=request.prompt,
        negative_prompt=request.negative_prompt,
        styles=request.prompt_styles,
        batch_size=request.batch_size,
        n_iter=request.n_iter,
        cfg_scale=request.cfg_scale,
        width=width,
        height=height,
        init_images=[image],
        mask=mask,
        mask_blur=request.mask_blur,
        inpainting_fill=request.inpainting_fill,
        resize_mode=request.resize_mode,
        denoising_strength=request.denoising_strength,
        image_cfg_scale=request.image_cfg_scale,
        inpaint_full_res=request.inpaint_full_res,
        inpaint_full_res_padding=request.inpaint_full_res_padding,
        inpainting_mask_invert=request.inpainting_mask_invert,
        override_settings=create_override_settings_dict(request.override_settings_texts),
    )

    p.scripts = scripts or modules.scripts.scripts_img2img
    p.script_args = request.script_args
    p.user = request.user

    if shared.opts.enable_console_prompts:
        print(f"\nimg2img: {request.prompt}", file=shared.progress_print_out)

    return p


def run_batch(p, request, *, to_scale=False, scale_by=1.0, use_png_info=False, png_info_props=None, png_info_dir=None):
    """Runs an img2img batch over a directory or an upload; `p` is built for batch mode (mode 5)."""
    from modules import img2img

    if request.img2img_batch_source_type == "upload":
        assert isinstance(request.img2img_batch_upload, list) and request.img2img_batch_upload
        return img2img.process_batch(p, request.img2img_batch_upload, "", "", request.script_args, to_scale=to_scale, scale_by=scale_by, use_png_info=use_png_info, png_info_props=png_info_props, png_info_dir=png_info_dir)

    assert not shared.cmd_opts.hide_ui_dir_config, "Launched with --hide-ui-dir-config, batch img2img disabled"
    png_info_dir = png_info_dir if not shared.cmd_opts.hide_ui_dir_config else ""
    return img2img.process_batch(p, request.img2img_batch_input_dir, request.img2img_batch_output_dir, request.img2img_batch_inpaint_mask_dir, request.script_args, to_scale=to_scale, scale_by=scale_by, use_png_info=use_png_info, png_info_props=png_info_props, png_info_dir=png_info_dir)


def run_generation(p, use_scripts=True):
    """Runs a request to completion and returns its Processed result.

    The scripts get the first go, since a selectable script may produce the results itself; when there is
    none, or it declines, the pipeline runs instead. `p` is closed and the progress bar is reset before
    returning, so callers only have to serialise the result.
    """
    with closing(p):
        processed = p.scripts.run(p, *p.script_args) if use_scripts else None

        if processed is None:
            processed = _processing().process_images(p)

    shared.total_tqdm.clear()

    return processed


def ui_results(processed):
    """The four outputs every generation tab returns: gallery, generation info, infotext and html log."""
    from modules.ui_common import plaintext_to_html

    generation_info_js = processed.js()
    if shared.opts.samples_log_stdout:
        print(generation_info_js)

    if shared.opts.do_not_show_images:
        processed.images = []

    return processed.images, generation_info_js, plaintext_to_html(processed.info), plaintext_to_html(processed.comments, classname="comments")
