"""Prompt analysis UI: a tool button in the txt2img tools row that opens a
dialog with what the parser sees, what looks wrong, and a cleaned-up prompt.
"""

import html

import gradio as gr

from modules import prompt_analyzer, ui_js

DIALOG_ID = "txt2img_prompt_analyze_dialog"
OUTPUT_ID = "txt2img_prompt_analyze_output"

EMPTY_MESSAGE = "提示词为空。"

LEVEL_LABELS = {
    "error": "错误",
    "warning": "警告",
    "info": "提示",
    "ok": "正常",
}


def _render_issue(issue):
    snippet = issue.get("snippet")
    snippet_html = f'<code class="prompt-analyze-snippet">{html.escape(snippet)}</code>' if snippet else ""
    return (
        f'<li class="prompt-analyze-issue {issue["level"]}">'
        f'<span class="prompt-analyze-level">{LEVEL_LABELS.get(issue["level"], issue["level"])}</span>'
        f'<span class="prompt-analyze-message">{html.escape(issue["message"])}</span>'
        f'{snippet_html}'
        '</li>'
    )


def _render_chunk(chunk, token_limit):
    return (
        f'<tr><td class="prompt-analyze-chunk-index">{chunk["index"]}</td>'
        f'<td class="prompt-analyze-chunk-text">{html.escape(chunk["text"])}</td>'
        f'<td class="prompt-analyze-chunk-tokens">{chunk["token_count"]}/{token_limit}</td></tr>'
    )


def _render_section(glyph, section_id, label, result):
    """Analysis of one prompt; `section_id` is 'pos' or 'neg'."""
    if result.get("empty"):
        body = f'<div class="prompt-analyze-empty">{EMPTY_MESSAGE}</div>'
        actions = ""
        optimized = ""
    else:
        optimized = result.get("optimized", "")
        issues = "".join(_render_issue(issue) for issue in result.get("issues", []))
        chunks = "".join(_render_chunk(chunk, prompt_analyzer.MAX_TOKENS_PER_CHUNK) for chunk in result.get("chunks", []))
        body = (
            f'<ul class="prompt-analyze-issues">{issues}</ul>'
            '<div class="prompt-analyze-section-title">分段</div>'
            f'<table class="prompt-analyze-chunks">{chunks}</table>'
        )
        actions = ""

    return (
        f'<section class="prompt-analyze-section" data-section="{section_id}">'
        '<div class="prompt-analyze-section-head">'
        f'<div class="prompt-analyze-section-title">{glyph} {label}</div>'
        f'<div class="prompt-analyze-subtitle">共 {result["token_count"]} token，'
        f'{len(result.get("chunks", []))} 段（BREAK 分段）</div>'
        f'{actions}'
        '</div>'
        f'<div class="prompt-analyze-section-body">{body}</div>'
        '</section>'
    )


def _render_optimized(all_sections):
    """Optimized prompts for every section, stacked at the bottom of the report,
    sharing one apply button."""
    blocks = []
    for section_id, glyph, label, result in all_sections:
        if result.get("empty"):
            optimized_html = f'<div class="prompt-analyze-empty">{EMPTY_MESSAGE}</div>'
        else:
            optimized_html = f'<pre class="prompt-analyze-optimized">{html.escape(result.get("optimized", ""))}</pre>'
        blocks.append(
            '<div class="prompt-analyze-optimized-block" '
            f'data-section="{section_id}" data-label="{html.escape(label)}">'
            f'<div class="prompt-analyze-optimized-label">{glyph} {label}</div>'
            f'{optimized_html}'
            '</div>'
        )
    if not blocks:
        return ""
    return (
        '<section class="prompt-analyze-section prompt-analyze-optimized-section">'
        '<div class="prompt-analyze-section-head">'
        '<div class="prompt-analyze-section-title">优化后的提示词</div>'
        '<div class="prompt-analyze-actions">'
        '<button type="button" class="prompt-analyze-apply" data-section="all">替换提示词和负面提示词</button>'
        '</div>'
        '</div>'
        '<div class="prompt-analyze-section-body">'
        f'{"".join(blocks)}'
        '</div>'
        '</section>'
    )


def render_report(positive, negative=None):
    sections = _render_section("▼", "pos", "提示词", positive)
    ordered = [("pos", "▼", "提示词", positive)]
    if negative is not None:
        sections += _render_section("▲", "neg", "负面提示词", negative)
        ordered.append(("neg", "▲", "负面提示词", negative))
    sections += _render_optimized(ordered)

    return (
        '<div class="prompt-analyze-modal">'
        '<div class="prompt-analyze-header">'
        '<div class="prompt-analyze-heading"><div class="prompt-analyze-title">提示词分析</div></div>'
        '<button type="button" class="prompt-analyze-close" title="Close">✕</button>'
        '</div>'
        f'<div class="prompt-analyze-body">{sections}</div>'
        '</div>'
    )


def analyze(prompt, negative_prompt=""):
    positive = prompt_analyzer.analyze_prompt(prompt or "")
    negative = prompt_analyzer.analyze_prompt(negative_prompt or "")
    return gr.update(value=render_report(positive, negative)), gr.update(visible=True)


def create_prompt_analyzer_ui(button, prompt_component, negative_prompt_component):
    """Dialog and the wiring that fills it on button click."""
    # Gradio 5 drops `visible=False` components from the DOM, and `visible="hidden"` does
    # not hide a layout container, so the dialog stays rendered and CSS hides it until the
    # popup opens it (see .popup-dialog in html/style.css).
    with gr.Group(elem_id=DIALOG_ID, elem_classes="popup-dialog prompt-analyze-dialog") as dialog:
        output = gr.HTML(elem_id=OUTPUT_ID, value="")

    button.click(
        fn=analyze,
        inputs=[prompt_component, negative_prompt_component],
        outputs=[output, dialog],
    ).then(fn=None, js=ui_js.popup_id(DIALOG_ID))

    return output
