import gradio as gr
from contextlib import ExitStack
from dataclasses import dataclass, field
from functools import reduce
from typing import Any, Callable

from modules import extra_networks, progress, prompt_parser, script_callbacks, scripts, shared, shared_items, ui_extra_networks_mount, ui_js, ui_output_panel, ui_toprow
from modules.sd_hijack import model_hijack
from modules.ui_components import ResizeHandleRow


def ordered_ui_categories():
    user_order = {x.strip(): i * 2 + 1 for i, x in enumerate(shared.opts.ui_reorder_list)}

    for _, category in sorted(enumerate(shared_items.ui_reorder_categories()), key=lambda x: user_order.get(x[1], x[0] * 2 + 0)):
        yield category


def create_override_settings_dropdown(tabname, row):
    dropdown = gr.Dropdown([], label="Override settings", visible=False, elem_id=f"{tabname}_override_settings", multiselect=True)

    dropdown.change(
        fn=lambda x: gr.Dropdown.update(visible=bool(x)),
        inputs=[dropdown],
        outputs=[dropdown],
    )

    return dropdown



def update_token_counter(text, steps, styles, *, is_positive=True):
    params = script_callbacks.BeforeTokenCounterParams(text, steps, styles, is_positive=is_positive)
    script_callbacks.before_token_counter_callback(params)
    text = params.prompt
    steps = params.steps
    styles = params.styles
    is_positive = params.is_positive

    if shared.opts.include_styles_into_token_counters:
        apply_styles = shared.prompt_styles.apply_styles_to_prompt if is_positive else shared.prompt_styles.apply_negative_styles_to_prompt
        text = apply_styles(text, styles)

    try:
        text, _ = extra_networks.parse_prompt(text)

        if is_positive:
            _, prompt_flat_list, _ = prompt_parser.get_multicond_prompt_list([text])
        else:
            prompt_flat_list = [text]

        prompt_schedules = prompt_parser.get_learned_conditioning_prompt_schedules(prompt_flat_list, steps)

    except Exception:
        # a parsing error can happen here during typing, and we don't want to bother the user with
        # messages related to it in console
        prompt_schedules = [[[steps, text]]]

    flat_prompts = reduce(lambda list1, list2: list1+list2, prompt_schedules)
    prompts = [prompt_text for step, prompt_text in flat_prompts]
    token_count, max_length = max([model_hijack.get_prompt_lengths(prompt) for prompt in prompts], key=lambda args: args[0])
    return f"<span class='gr-box gr-text-input'>{token_count}/{max_length}</span>"


def update_negative_prompt_token_counter(*args):
    return update_token_counter(*args, is_positive=False)


def wire_token_counters(tab, steps):
    toprow = tab.toprow
    toprow.ui_styles.dropdown.change(fn=update_token_counter, inputs=[toprow.prompt, steps, toprow.ui_styles.dropdown], outputs=[toprow.token_counter])
    toprow.ui_styles.dropdown.change(fn=update_negative_prompt_token_counter, inputs=[toprow.negative_prompt, steps, toprow.ui_styles.dropdown], outputs=[toprow.negative_token_counter])
    toprow.token_button.click(fn=update_token_counter, inputs=[toprow.prompt, steps, toprow.ui_styles.dropdown], outputs=[toprow.token_counter])
    toprow.negative_token_button.click(fn=update_negative_prompt_token_counter, inputs=[toprow.negative_prompt, steps, toprow.ui_styles.dropdown], outputs=[toprow.negative_token_counter])


def wire_restore_progress(tab):
    """Wires the tab's restore-progress button to restore the output panel from the browser's saved state."""
    toprow = tab.toprow
    toprow.restore_progress_button.click(
        fn=progress.restore_progress,
        _js=ui_js.restore_progress(tab.tabname),
        inputs=[tab.dummy_component],
        outputs=tab.output_panel.outputs(),
        show_progress=False,
    )


@dataclass
class GenerationTab:
    """One assembled generation tab: interface, toprow, output panel, extra networks, and whatever its wiring exports."""

    tabname: str
    is_img2img: bool
    interface: Any = None
    generation_tab: Any = None
    toprow: Any = None
    dummy_component: Any = None
    output_panel: Any = None
    extra_networks_ui: Any = None
    components: dict = field(default_factory=dict)
    exports: dict = field(default_factory=dict)


def create_generation_tab(*, is_img2img: bool, build_category: Callable, wire: Callable, dummy_component=None) -> GenerationTab:
    """Assembles a txt2img/img2img tab around the per-tab category builder and event wiring.

    Owns the skeleton shared by both tabs: script selection, toprow, the Generation tab with its settings
    column, category ordering, output panel creation and extra-network mounting. `build_category(tab, category)`
    is called for every ordered category; `wire(tab)` runs after the output panel exists and returns values
    needed outside the tab (stored in `tab.exports`).
    """

    tabname = "img2img" if is_img2img else "txt2img"
    scripts_module = scripts.scripts_img2img if is_img2img else scripts.scripts_txt2img

    scripts.scripts_current = scripts_module
    scripts_module.initialize_scripts(is_img2img=is_img2img)

    outdir = shared.opts.outdir_img2img_samples if is_img2img else shared.opts.outdir_txt2img_samples
    settings_in_accordion = shared.opts.img2img_settings_accordion if is_img2img else shared.opts.txt2img_settings_accordion

    with gr.Blocks(analytics_enabled=False) as interface:
        toprow = ui_toprow.Toprow(is_img2img=is_img2img, is_compact=shared.opts.compact_prompt_box)

        if dummy_component is None:
            dummy_component = gr.Label(visible=False)

        extra_tabs = gr.Tabs(elem_id=f"{tabname}_extra_tabs", elem_classes=["extra-networks"])
        extra_tabs.__enter__()

        tab = GenerationTab(tabname=tabname, is_img2img=is_img2img, interface=interface, toprow=toprow, dummy_component=dummy_component)

        with gr.Tab("Generation", id=f"{tabname}_generation") as generation_tab, ResizeHandleRow(equal_height=False):
            tab.generation_tab = generation_tab

            with ExitStack() as stack:
                if settings_in_accordion:
                    stack.enter_context(gr.Accordion("Open for Settings", open=False))
                stack.enter_context(gr.Column(variant='compact', elem_id=f"{tabname}_settings"))

                scripts_module.prepare_ui()

                for category in ordered_ui_categories():
                    build_category(tab, category)

                    if category not in {"accordions"}:
                        scripts_module.setup_ui_for_section(category)

            tab.output_panel = ui_output_panel.mount(tabname, outdir, toprow)
            tab.exports = wire(tab) or {}

        tab.extra_networks_ui = ui_extra_networks_mount.mount(interface, [generation_tab], tabname, tab.output_panel.gallery)

        extra_tabs.__exit__()

    return tab
