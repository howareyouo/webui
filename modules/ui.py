import mimetypes
import os
import sys
import warnings

import gradio as gr
import gradio.utils
from PIL import Image, PngImagePlugin  # noqa: F401
from modules.call_queue import wrap_gradio_gpu_call, wrap_queued_call, wrap_gradio_call, wrap_gradio_call_no_job # noqa: F401

from modules import gradio_extensons, sd_schedulers  # noqa: F401
from modules import script_callbacks, ui_extensions, ui_common, ui_postprocessing, ui_loadsave, ui_settings, ui_checkpoint_merger, scripts, ui_generation_tab, ui_js, ui_pnginfo, ui_prompt_styles
from modules.ui_common import create_refresh_button  # noqa: F401
from modules.paths import script_path
from modules.ui_gradio_extensions import reload_javascript

from modules.shared import opts, cmd_opts

import modules.ui_paste_params as parameters_copypaste
import modules.shared as shared
from modules.infotext_utils import image_from_url_text
# re-exported for extensions and scripts that import these symbols from modules.ui
from modules.ui_constants import random_symbol, reuse_symbol, paste_symbol, refresh_symbol, save_style_symbol, apply_style_symbol, clear_prompt_symbol, extra_networks_symbol, switch_values_symbol, restore_progress_symbol, detect_image_size_symbol  # noqa: F401
from modules.ui_prompt_tokens import update_token_counter, update_negative_prompt_token_counter  # noqa: F401
from modules.ui_generation_tab import ordered_ui_categories, create_override_settings_dropdown  # noqa: F401
from modules.ui_txt2img import build_txt2img_category, wire_txt2img, calc_resolution_hires  # noqa: F401
from modules.ui_img2img import build_img2img_category, wire_img2img, resize_from_to_html  # noqa: F401
from modules.ui_api import setup_ui_api  # noqa: F401

create_setting_component = ui_settings.create_setting_component

warnings.filterwarnings("default" if opts.show_warnings else "ignore", category=UserWarning)
# Gradio 5 dropped its custom GradioDeprecationWarning class and emits plain DeprecationWarning.
warnings.filterwarnings("default" if opts.show_gradio_deprecation_warnings else "ignore", category=DeprecationWarning)
# Known Gradio 5.50 deprecations this repo cannot act on: Blocks.launch() has no theme parameter
# until Gradio 6, and the 422 constant is deprecated in the starlette version Gradio uses.
warnings.filterwarnings("ignore", message=r"The 'theme' parameter in the Blocks constructor will be removed.*", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=r"'HTTP_422_UNPROCESSABLE_ENTITY' is deprecated.*", category=DeprecationWarning)
# Gradio 5.50 warns on every gr.HTML(padding=True), even when padding is passed explicitly; keep the padding.
warnings.filterwarnings("ignore", message=r"The default value of 'padding' in gr\.HTML will be changed.*", category=DeprecationWarning)

# this is a fix for Windows users. Without it, javascript files will be served with text/html content-type and the browser will not show any UI
mimetypes.init()
mimetypes.add_type('application/javascript', '.js')
mimetypes.add_type('application/javascript', '.mjs')

# Likewise, add explicit content-type header for certain missing image types
mimetypes.add_type('image/webp', '.webp')
mimetypes.add_type('image/avif', '.avif')

if not cmd_opts.share and not cmd_opts.listen:
    # fix gradio phoning home
    gradio.utils.version_check = lambda: None
    gradio.utils.get_local_ip_address = lambda: '127.0.0.1'

if cmd_opts.ngrok is not None:
    import modules.ngrok as ngrok
    print('ngrok authtoken detected, trying to connect...')
    ngrok.connect(
        cmd_opts.ngrok,
        cmd_opts.port if cmd_opts.port is not None else 7860,
        cmd_opts.ngrok_options
        )


def gr_show(visible=True):
    return {"visible": visible, "__type__": "update"}


sample_img2img = "assets/stable-samples/img2img/sketch-mountains-input.jpg"
sample_img2img = sample_img2img if os.path.exists(sample_img2img) else None

plaintext_to_html = ui_common.plaintext_to_html


def send_gradio_gallery_to_image(x):
    if len(x) == 0:
        return None
    return image_from_url_text(x[0])


class UiTab:
    """One tab of the main UI.

    component, label and elem_id are the tuple extensions return from script_callbacks.on_ui_tabs;
    paste_fields is optional data kept with the tab for code that needs to reach its components.
    """

    def __init__(self, component, label, elem_id, paste_fields=None):
        self.component = component
        self.label = label
        self.elem_id = elem_id
        self.paste_fields = paste_fields


ui_tabs = []


def register_tab(component, label, elem_id, *, paste_fields=None):
    ui_tabs.append(UiTab(component, label, elem_id, paste_fields))


def find_tab(elem_id):
    for tab in ui_tabs:
        if tab.elem_id == elem_id:
            return tab
    return None


def create_ui():
    reload_javascript()

    parameters_copypaste.reset()
    ui_tabs.clear()

    settings = ui_settings.UiSettings()
    settings.register_settings()

    txt2img_tab = ui_generation_tab.create_generation_tab(
        is_img2img=False,
        build_category=build_txt2img_category,
        wire=wire_txt2img,
    )
    txt2img_interface = txt2img_tab.interface
    txt2img_paste_fields = txt2img_tab.exports["paste_fields"]

    img2img_tab = ui_generation_tab.create_generation_tab(
        is_img2img=True,
        build_category=build_img2img_category,
        wire=wire_img2img,
        dummy_component=txt2img_tab.dummy_component,
    )
    img2img_interface = img2img_tab.interface
    image_cfg_scale = img2img_tab.exports["image_cfg_scale"]
    img2img_paste_fields = img2img_tab.exports["paste_fields"]

    dummy_component = txt2img_tab.dummy_component

    scripts.scripts_current = None

    with gr.Blocks(analytics_enabled=False) as extras_interface:
        ui_postprocessing.create_ui()

    pnginfo_interface = ui_pnginfo.create_ui()

    modelmerger_ui = ui_checkpoint_merger.UiCheckpointMerger()

    loadsave = ui_loadsave.UiLoadsave(cmd_opts.ui_config_file)
    ui_settings_from_file = loadsave.ui_settings.copy()

    settings.create_ui(loadsave, dummy_component)

    register_tab(txt2img_interface, "txt2img", "txt2img", paste_fields=txt2img_paste_fields)
    register_tab(img2img_interface, "img2img", "img2img", paste_fields=img2img_paste_fields)
    register_tab(extras_interface, "Extras", "extras")
    register_tab(pnginfo_interface, "PNG Info", "pnginfo")
    register_tab(modelmerger_ui.blocks, "Checkpoint Merger", "modelmerger")

    # extensions return the same (component, label, elem_id) tuples from script_callbacks.on_ui_tabs
    for tab in script_callbacks.ui_tabs_callback():
        register_tab(*tab)

    register_tab(settings.interface, "Settings", "settings")
    register_tab(ui_extensions.create_ui(), "Extensions", "extensions")

    shared.tab_names = [tab.label for tab in ui_tabs]

    with gr.Blocks(theme=shared.gradio_theme, analytics_enabled=False, title="Stable Diffusion") as demo:
        settings.add_quicksettings()

        parameters_copypaste.connect_paste_params_buttons()

        with gr.Tabs(elem_id="tabs") as tabs:
            tab_order = {k: i for i, k in enumerate(opts.ui_tab_order)}
            sorted_tabs = sorted(ui_tabs, key=lambda tab: tab_order.get(tab.label, 9999))

            for tab in sorted_tabs:
                if tab.label in shared.opts.hidden_tabs:
                    continue
                with gr.TabItem(tab.label, id=tab.elem_id, elem_id=f"tab_{tab.elem_id}"):
                    tab.component.render()

                if tab.elem_id not in ["extensions", "settings"]:
                    loadsave.add_block(tab.component, tab.elem_id)

            ui_prompt_styles.setup_tab_switch_refresh(tabs)

            loadsave.add_component(f"webui/Tabs@{tabs.elem_id}", tabs)

            loadsave.setup_ui()

        if os.path.exists(os.path.join(script_path, "notification.mp3")) and shared.opts.notification_audio:
            gr.Audio(interactive=False, value=os.path.join(script_path, "notification.mp3"), elem_id="audio_notification", visible=False)

        footer = shared.html("footer.html")
        footer = footer.format(versions=versions_html(), api_docs="/docs" if shared.cmd_opts.api else "https://github.com/AUTOMATIC1111/stable-diffusion-webui/wiki/API")
        gr.HTML(footer, elem_id="footer")

        settings.add_functionality(demo)

        update_image_cfg_scale_visibility = lambda: gr.update(visible=shared.sd_model and shared.sd_model.cond_stage_key == "edit")
        settings.text_settings.change(fn=update_image_cfg_scale_visibility, inputs=[], outputs=[image_cfg_scale])
        demo.load(fn=update_image_cfg_scale_visibility, inputs=[], outputs=[image_cfg_scale], js=ui_js.gradio_app_loaded())

        modelmerger_ui.setup_ui(dummy_component=dummy_component, sd_model_checkpoint_component=settings.component_dict['sd_model_checkpoint'])

    if ui_settings_from_file != loadsave.ui_settings:
        loadsave.dump_defaults()
    demo.ui_loadsave = loadsave

    return demo


def versions_html():
    import torch
    import launch

    python_version = ".".join([str(x) for x in sys.version_info[0:3]])
    commit = launch.commit_hash()
    tag = launch.git_tag()

    if shared.xformers_available:
        import xformers
        xformers_version = xformers.__version__
    else:
        xformers_version = "N/A"

    return f"""
version: <a href="https://github.com/AUTOMATIC1111/stable-diffusion-webui/commit/{commit}">{tag}</a>
&#x2000;•&#x2000;
python: <span title="{sys.version}">{python_version}</span>
&#x2000;•&#x2000;
torch: {getattr(torch, '__long_version__',torch.__version__)}
&#x2000;•&#x2000;
xformers: {xformers_version}
&#x2000;•&#x2000;
gradio: {gr.__version__}
&#x2000;•&#x2000;
checkpoint: <a id="sd_checkpoint_hash">N/A</a>
"""

