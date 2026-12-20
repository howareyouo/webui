import sys
from types import SimpleNamespace

import pytest
import modules.paths  # noqa: F401  (puts repositories/ on sys.path, as launch.py does)

from modules import generation


class FakeProcessing:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)
        self.closed = False

    def close(self):
        self.closed = True


@pytest.fixture
def patched(monkeypatch):
    shared = SimpleNamespace(
        sd_model=object(),
        opts=SimpleNamespace(
            enable_console_prompts=False,
            outdir_samples="",
            outdir_txt2img_samples="txt-samples",
            outdir_txt2img_grids="txt-grids",
            outdir_img2img_samples="img-samples",
            outdir_img2img_grids="img-grids",
            outdir_grids="",
            samples_log_stdout=False,
            do_not_show_images=False,
        ),
        total_tqdm=SimpleNamespace(clear=lambda: None),
        progress_print_out=None,
    )
    monkeypatch.setattr(generation, "shared", shared)

    infotext = SimpleNamespace(create_override_settings_dict=lambda pairs: {"overridden": list(pairs)})
    proc = SimpleNamespace(StableDiffusionProcessingTxt2Img=FakeProcessing, StableDiffusionProcessingImg2Img=FakeProcessing)
    img_mod = SimpleNamespace(fix_image=lambda img: img)
    scripts_mod = SimpleNamespace(scripts_txt2img=object(), scripts_img2img=object())
    for name, mod in {"modules.infotext_utils": infotext, "modules.processing": proc, "modules.images": img_mod, "modules.scripts": scripts_mod}.items():
        monkeypatch.setitem(sys.modules, name, mod)
    monkeypatch.setitem(sys.modules, "modules", SimpleNamespace(
        infotext_utils=infotext, processing=proc, images=img_mod, scripts=scripts_mod,
    )) if "modules" not in sys.modules else None
    import modules as modules_pkg
    for attr, mod in {"infotext_utils": infotext, "processing": proc, "images": img_mod, "scripts": scripts_mod}.items():
        monkeypatch.setattr(modules_pkg, attr, mod, raising=False)

    return shared


def txt2img_values(**overrides):
    values = {name: None for name in generation.txt2img_request_fields}
    values.update(
        prompt="a cat",
        negative_prompt="",
        prompt_styles=[],
        n_iter=1,
        batch_size=1,
        cfg_scale=7.0,
        width=512,
        height=512,
        enable_hr=False,
        denoising_strength=0.3,
        hr_scale=2.0,
        hr_upscaler="Latent",
        hr_second_pass_steps=0,
        hr_resize_x=0,
        hr_resize_y=0,
        hr_checkpoint_name="Use same checkpoint",
        hr_sampler_name="Use same sampler",
        hr_scheduler="Use same scheduler",
        hr_prompt="",
        hr_negative_prompt="",
        override_settings_texts=[],
    )
    values.update(overrides)
    return values


def test_txt2img_request_maps_positional_values_to_named_fields(patched):
    values = txt2img_values()
    req = generation.txt2img_request([values[name] for name in generation.txt2img_request_fields], ["script-arg"], user="alice")

    assert req.prompt == "a cat"
    assert req.width == 512
    assert req.script_args == ["script-arg"]
    assert req.user == "alice"


def test_build_txt2img_processing_hides_gradio_defaults_and_hires_flags(patched):
    req = generation.txt2img_request([txt2img_values(enable_hr=False)[name] for name in generation.txt2img_request_fields], [])
    scripts = object()

    p = generation.build_txt2img_processing(req, force_enable_hr=True, scripts=scripts)

    assert p.enable_hr is True
    assert p.hr_checkpoint_name is None
    assert p.hr_sampler_name is None
    assert p.hr_scheduler is None
    assert p.outpath_samples == "txt-samples"
    assert p.outpath_grids == "txt-grids"
    assert p.scripts is scripts
    assert p.script_args == []
    assert p.override_settings == {"overridden": []}


def img2img_values(**overrides):
    values = {name: None for name in generation.img2img_request_fields}
    values.update(
        mode=0,
        prompt="a cat",
        negative_prompt="",
        prompt_styles=[],
        init_img=object(),
        sketch=None,
        init_img_with_mask=None,
        inpaint_color_sketch=None,
        inpaint_color_sketch_orig=None,
        init_img_inpaint=None,
        init_mask_inpaint=None,
        mask_blur=4,
        mask_alpha=0,
        inpainting_fill=0,
        n_iter=1,
        batch_size=1,
        cfg_scale=7.0,
        image_cfg_scale=None,
        denoising_strength=0.5,
        selected_scale_tab=0,
        width=512,
        height=512,
        scale_by=1.0,
        resize_mode=0,
        inpaint_full_res=True,
        inpaint_full_res_padding=0,
        inpainting_mask_invert=0,
        override_settings_texts=[],
        img2img_batch_use_png_info=False,
        img2img_batch_png_info_props=[],
        img2img_batch_png_info_dir="",
        img2img_batch_source_type="upload",
        img2img_batch_upload=None,
    )
    values.update(overrides)
    return values


class FakeImage:
    def __init__(self, width=100, height=50, name="init"):
        self.width = width
        self.height = height
        self.name = name


def test_resolve_img2img_image_picks_mode_and_sizes(patched, monkeypatch):

    init = FakeImage(100, 50)
    req = generation.img2img_request([img2img_values(init_img=init, selected_scale_tab=1, scale_by=2.0)[n] for n in generation.img2img_request_fields], [])

    p = generation.build_img2img_processing(req, scripts=object())

    assert p.init_images == [init]
    assert p.mask is None
    assert (p.width, p.height) == (200, 100)
    assert p.outpath_samples == "img-samples"
    assert p.override_settings == {"overridden": []}


def test_resolve_img2img_image_requires_image_when_scaling(patched, monkeypatch):

    req = generation.img2img_request([img2img_values(init_img=None, sketch=None, selected_scale_tab=1, scale_by=2.0)[n] for n in generation.img2img_request_fields], [])

    with pytest.raises(AssertionError):
        generation.build_img2img_processing(req)


def test_ui_results_uses_shared_opts_not_bare_opts(patched):
    """Regression: ui_results read bare `opts` and crashed on the first live generation."""
    import types

    html_mod = types.ModuleType("modules.ui_common")
    html_mod.plaintext_to_html = lambda text, classname="": text
    sys.modules["modules.ui_common"] = html_mod

    processed = SimpleNamespace(
        js=lambda: "{}",
        info="info",
        comments="comments",
        images=["img"],
    )

    images, info_js, infotext, comments = generation.ui_results(processed)

    assert images == ["img"]
    assert info_js == "{}"
    assert infotext == "info"
    assert comments == "comments"

    patched.opts.samples_log_stdout = True
    generation.ui_results(processed)  # must not raise NameError
