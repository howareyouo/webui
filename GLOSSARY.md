# Stable Diffusion WebUI — UI Context

The browser-side UI layer (`script.js` + `javascript/`) drives the Gradio front-end: composing prompts, launching backend tasks, and browsing results. This glossary names the domain concepts that layer is organised around. Architecture vocabulary (module, interface, depth, seam) is not repeated here; see the `/codebase-design` skill.

## Language

**Task**:
A single unit of backend work — a generation, an upscale, an extension check, or a module merge — identified by a task id and followed to completion through a progress feed.
_Avoid_: Job, request, operation

**Prompt**:
The positive or negative text that conditions a generation, edited in a textarea on the txt2img and img2img tabs.
_Avoid_: Input text, caption

**Prompt segment**:
One comma-separated component of a Prompt — a plain phrase, an extra-network tag, or a weighted group — the unit that reordering and weighting act on.
_Avoid_: Token, chunk, part

**Attention weight**:
The scalar attached to a Prompt segment that scales its influence, written as `(segment:1.3)` or `<tag:0.8>`.
_Avoid_: Strength, emphasis, magnitude

**Extra network**:
A user-supplied model card — embedding, LoRA, hypernetwork, or checkpoint — that can be inserted into a Prompt as a tag.
_Avoid_: Resource, asset, extension

**Tab**:
A top-level section of the UI (txt2img, img2img, Extras) with its own elements and an active/inactive state.
_Avoid_: Page, view, panel

**Gallery**:
The grid of result thumbnails on a Tab, from which one image is selected as current.
_Avoid_: Grid, results, thumbnail strip

**Option**:
A user setting from the settings store that UI behaviour reads and reacts to when it changes.
_Avoid_: Config, preference, flag

**Popup**:
The shared modal overlay used across the UI to show metadata, prompt history, hints, and editors.
_Avoid_: Dialog, modal, overlay
