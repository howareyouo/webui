import gradio as gr

from modules import shared, ui_ids, ui_prompt_styles, ui_prompt_history, ui_prompt_analyzer, ui_js
import modules.images

from modules.ui_components import ToolButton
from modules.ui_constants import paste_symbol, clear_prompt_symbol, restore_progress_symbol, prompt_history_symbol


class Toprow:
    """Creates a top row UI with prompts, generate button, styles, extra little buttons for things, and enables some functionality related to their operation"""

    prompt = None
    prompt_img = None
    negative_prompt = None

    button_interrogate = None
    button_deepbooru = None

    interrupt = None
    interrupting = None
    skip = None
    submit = None

    paste = None
    clear_prompt_button = None
    apply_styles = None
    restore_progress_button = None
    prompt_history_button = None
    prompt_analyze_button = None

    token_counter = None
    token_button = None
    negative_token_counter = None
    negative_token_button = None

    ui_styles = None

    submit_box = None

    def __init__(self, is_img2img, is_compact=False, id_part=None):
        if id_part is None:
            id_part = "img2img" if is_img2img else "txt2img"

        self.id_part = id_part
        self.ids = ui_ids.tab(id_part)
        self.is_img2img = is_img2img
        self.is_compact = is_compact

        if not is_compact:
            with gr.Row(elem_id=self.ids.toprow, variant="compact"):
                self.create_classic_toprow()
        else:
            self.create_submit_box()
            self.create_compact_toprow()

        missing = [name for name in ("prompt", "negative_prompt", "ui_styles") if getattr(self, name, None) is None]
        if missing:
            raise RuntimeError(f"Toprow ({self.id_part}) was built without required components: {', '.join(missing)}")

    def create_classic_toprow(self):
        self.create_prompts()

        with gr.Column(scale=1, elem_id=self.ids.actions_column):
            self.create_submit_box()

            self.create_tools_row()

            self.create_styles_ui()

    def create_compact_toprow(self):
        """Compact layout used to build prompt/tools/styles lazily from ui.py, which crashed whenever a script
        dropped the "prompt" category from ordered_ui_categories(). ui.py reads ui_styles and prompt as soon as
        Toprow exists, so everything it depends on has to be built here."""
        self.create_prompts()

        with gr.Row(elem_classes=["toprow-compact-stylerow"]):
            with gr.Column(elem_classes=["toprow-compact-tools"]):
                self.create_tools_row()
            with gr.Column():
                self.create_styles_ui()

    def create_inline_toprow_image(self):
        if not self.is_compact:
            return

        self.submit_box.render()

    def create_prompts(self):
        with gr.Column(elem_id=self.ids.prompt_container, elem_classes=["prompt-container-compact"] if self.is_compact else [], scale=6):
            with gr.Row(elem_id=self.ids.prompt_row, elem_classes=["prompt-row"]):
                self.prompt = gr.Textbox(label="Prompt", elem_id=self.ids.prompt, show_label=False, lines=3, placeholder="Prompt", elem_classes=["prompt"])
                self.prompt_img = gr.File(label="", elem_id=self.ids.prompt_image, file_count="single", type="binary", visible=False)

            with gr.Row(elem_id=self.ids.neg_prompt_row, elem_classes=["prompt-row"]):
                self.negative_prompt = gr.Textbox(label="Negative prompt", elem_id=self.ids.neg_prompt, show_label=False, lines=2, placeholder="Negative prompt", elem_classes=["prompt"])

        self.prompt_img.change(
            fn=modules.images.image_data,
            inputs=[self.prompt_img],
            outputs=[self.prompt, self.prompt_img],
            show_progress=False,
        )

    def create_submit_box(self):
        with gr.Row(elem_id=self.ids.generate_box, elem_classes=["generate-box"] + (["generate-box-compact"] if self.is_compact else []), render=not self.is_compact) as submit_box:
            self.submit_box = submit_box

            self.interrupt = gr.Button('Interrupt', elem_id=self.ids.interrupt, elem_classes="generate-box-interrupt", tooltip="End generation immediately or after completing current batch")
            self.skip = gr.Button('Skip', elem_id=self.ids.skip, elem_classes="generate-box-skip", tooltip="Stop generation of current batch and continues onto next batch")
            self.interrupting = gr.Button('Interrupting...', elem_id=self.ids.interrupting, elem_classes="generate-box-interrupting", tooltip="Interrupting generation...")
            self.submit = gr.Button('Generate', elem_id=self.ids.generate, variant='primary', tooltip="Right click generate forever menu")

            def interrupt_function():
                if not shared.state.stopping_generation and shared.state.job_count > 1 and shared.opts.interrupt_after_current:
                    shared.state.stop_generating()
                    gr.Info("Generation will stop after finishing this image, click again to stop immediately.")
                else:
                    shared.state.interrupt()

            self.skip.click(fn=shared.state.skip)
            self.interrupt.click(fn=interrupt_function, js=ui_js.show_submit_interrupting_placeholder(self.id_part))
            self.interrupting.click(fn=interrupt_function)

    def create_tools_row(self):
        with gr.Row(elem_id=self.ids.tools):
            self.paste = ToolButton(value=paste_symbol, elem_id="paste", tooltip="Read generation parameters from prompt or last generation if prompt is empty into user interface.")
            self.clear_prompt_button = ToolButton(value=clear_prompt_symbol, elem_id=self.ids.clear_prompt, tooltip="Clear prompt")
            self.apply_styles = ToolButton(value=ui_prompt_styles.styles_materialize_symbol, elem_id=self.ids.style_apply, tooltip="Apply all selected styles to prompts.")

            if self.id_part == "txt2img":
                self.prompt_history_button = ToolButton(value=prompt_history_symbol, elem_id=self.ids.prompt_history, tooltip="Open recent prompt history")
                self.prompt_analyze_button = ToolButton(value="🔍", elem_id=self.ids.prompt_analyze, tooltip="Analyze and optimize the current prompt")

            if self.is_img2img:
                self.button_interrogate = ToolButton('📎', tooltip='Interrogate CLIP - use CLIP neural network to create a text describing the image, and put it into the prompt field', elem_id="interrogate")
                self.button_deepbooru = ToolButton('📦', tooltip='Interrogate DeepBooru - use DeepBooru neural network to create a text describing the image, and put it into the prompt field', elem_id="deepbooru")

            # Gradio 5 drops `visible=False` components from the DOM; this button is only a
            # JS trigger target (restore progress), so keep it rendered but hidden.
            self.restore_progress_button = ToolButton(value=restore_progress_symbol, elem_id=self.ids.restore_progress, visible="hidden", tooltip="Restore progress")

            # Gradio 5 drops `visible=False` components from the DOM; JS (tokenCounters.js,
            # prompt-bracket-checker.js) and the hidden trigger buttons need these elements present.
            self.token_counter = gr.HTML(value="<span>0/75</span>", elem_id=self.ids.token_counter, elem_classes=["token-counter"], visible="hidden")
            self.token_button = gr.Button(visible="hidden", elem_id=self.ids.token_button, elem_classes=["token-button"])
            self.negative_token_counter = gr.HTML(value="<span>0/75</span>", elem_id=self.ids.negative_token_counter, elem_classes=["token-counter"], visible="hidden")
            self.negative_token_button = gr.Button(visible="hidden", elem_id=self.ids.negative_token_button, elem_classes=["token-button"])

            self.clear_prompt_button.click(
                fn=lambda *x: x,
                js=ui_js.confirm_clear_prompt(),
                inputs=[self.prompt, self.negative_prompt],
                outputs=[self.prompt, self.negative_prompt],
            )

        if self.prompt_history_button is not None:
            ui_prompt_history.create_prompt_history_ui(self.prompt_history_button)

        if self.prompt_analyze_button is not None:
            ui_prompt_analyzer.create_prompt_analyzer_ui(self.prompt_analyze_button, self.prompt, self.negative_prompt)

    def create_styles_ui(self):
        self.ui_styles = ui_prompt_styles.UiPromptStyles(self.id_part, self.prompt, self.negative_prompt)
        self.ui_styles.setup_apply_button(self.apply_styles)
