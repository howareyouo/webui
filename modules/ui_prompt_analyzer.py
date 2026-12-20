"""Prompt analysis UI: a tool button in the txt2img tools row that opens a
dialog with what the parser sees, what looks wrong, and a cleaned-up prompt.
"""

import html

import gradio as gr

from modules import prompt_analyzer, ui_js

DIALOG_ID = "txt2img_prompt_analyze_dialog"
OUTPUT_ID = "txt2img_prompt_analyze_output"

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


def _render_chunk(chunk):
    return (
        f'<tr><td class="prompt-analyze-chunk-index">{chunk["index"]}</td>'
        f'<td class="prompt-analyze-chunk-text">{html.escape(chunk["text"])}</td>'
        f'<td class="prompt-analyze-chunk-tokens">{chunk["token_count"]}/{prompt_analyzer.MAX_TOKENS_PER_CHUNK}</td></tr>'
    )


def render_report(result):
    if result.get("empty"):
        return (
            '<div class="prompt-analyze-modal">'
            '<div class="prompt-analyze-header"><div class="prompt-analyze-title">提示词分析</div>'
            '<button type="button" class="prompt-analyze-close" title="Close">✕</button></div>'
            '<div class="prompt-analyze-body"><div class="prompt-analyze-empty">提示词为空。</div></div>'
            '</div>'
        )

    issues = "".join(_render_issue(issue) for issue in result.get("issues", []))
    chunks = "".join(_render_chunk(chunk) for chunk in result.get("chunks", []))

    return (
        '<div class="prompt-analyze-modal">'
        '<div class="prompt-analyze-header">'
        '<div class="prompt-analyze-heading">'
        '<div class="prompt-analyze-title">提示词分析</div>'
        f'<div class="prompt-analyze-subtitle">共 {result["token_count"]} token，'
        f'{len(result.get("chunks", []))} 段（BREAK 分段）</div>'
        '</div>'
        '<button type="button" class="prompt-analyze-close" title="Close">✕</button>'
        '</div>'
        '<div class="prompt-analyze-body">'
        f'<ul class="prompt-analyze-issues">{issues}</ul>'
        '<div class="prompt-analyze-section-title">分段</div>'
        f'<table class="prompt-analyze-chunks">{chunks}</table>'
        '<div class="prompt-analyze-section-title">优化后的提示词</div>'
        f'<pre class="prompt-analyze-optimized">{html.escape(result.get("optimized", ""))}</pre>'
        '<div class="prompt-analyze-actions">'
        '<button type="button" class="prompt-analyze-apply">替换提示词</button>'
        '</div>'
        '</div>'
        '</div>'
    )


def analyze(prompt):
    return render_report(prompt_analyzer.analyze_prompt(prompt or ""))


def create_prompt_analyzer_ui(button, prompt_component):
    """Dialog and the wiring that fills it on button click."""
    with gr.Box(elem_id=DIALOG_ID, elem_classes="popup-dialog prompt-analyze-dialog") as dialog:
        output = gr.HTML(elem_id=OUTPUT_ID, value="")

    dialog.visible = False

    button.click(
        fn=analyze,
        inputs=[prompt_component],
        outputs=[output],
    ).then(fn=None, _js=ui_js.popup_id(DIALOG_ID))

    return output
