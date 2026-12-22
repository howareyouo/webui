import gradio as gr
from gradio.context import Context

from modules import ui_js


class FormComponent:
    def get_expected_parent(self):
        return gr.components.Form


gr.Dropdown.get_expected_parent = FormComponent.get_expected_parent


HIDDEN_CLASS = "hidden"

# Layout containers accept `visible` as a bool, so `visible="hidden"` merely reads as truthy.
# They are hidden with a class instead, which html/style.css maps to `display: none`.
LAYOUT_CLASSES = (gr.Row, gr.Column, gr.Group)


def hidden(component_cls, *args, **kwargs):
    """Creates a component that JavaScript clicks or fills but the user never sees.

    `visible="hidden"` keeps the component in the DOM, so `element.click()` still works on it,
    while `visible=False` would remove it and leave the JavaScript targeting nothing.
    """
    if issubclass(component_cls, LAYOUT_CLASSES):
        classes = kwargs.get("elem_classes")
        if isinstance(classes, str):
            classes = [classes]
        kwargs["elem_classes"] = [*(classes or []), HIDDEN_CLASS]
    else:
        kwargs["visible"] = "hidden"
    return component_cls(*args, **kwargs)


def hidden_update(visible, component=None, **kwargs):
    """An `gr.update` that shows or hides a component created with `hidden()`."""
    if component is not None and isinstance(component, LAYOUT_CLASSES):
        classes = [cls for cls in (component.elem_classes or []) if cls != HIDDEN_CLASS]
        if not visible:
            classes.append(HIDDEN_CLASS)
        return gr.update(elem_classes=classes, **kwargs)
    return gr.update(visible=True if visible else "hidden", **kwargs)


class ToolButton(FormComponent, gr.Button):
    """Small button with single emoji as text, fits inside gradio forms"""

    def __init__(self, value="Run", *, every=None, inputs=None, variant="secondary", size="lg", icon=None, link=None, visible=True, interactive=True, elem_id=None, elem_classes=None, render=True, key=None, preserved_by_key="value", scale=None, min_width=None, **kwargs):
        classes = list(elem_classes) if isinstance(elem_classes, (list, tuple)) else ([elem_classes] if elem_classes else [])
        super().__init__(value, every=every, inputs=inputs, variant=variant, size=size, icon=icon, link=link, visible=visible, interactive=interactive, elem_id=elem_id, elem_classes=["tool", *classes], render=render, key=key, preserved_by_key=preserved_by_key, scale=scale, min_width=min_width, **kwargs)

    def get_block_name(self):
        return "button"


class ResizeHandleRow(gr.Row):
    """Same as gr.Row but fits inside gradio forms"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.elem_classes.append("resize-handle-row")

    def get_block_name(self):
        return "row"


class FormRow(FormComponent, gr.Row):
    """Same as gr.Row but fits inside gradio forms"""

    def get_block_name(self):
        return "row"


class FormColumn(FormComponent, gr.Column):
    """Same as gr.Column but fits inside gradio forms"""

    def get_block_name(self):
        return "column"


class FormGroup(FormComponent, gr.Group):
    """Same as gr.Group but fits inside gradio forms"""

    def get_block_name(self):
        return "group"


class FormHTML(FormComponent, gr.HTML):
    """Same as gr.HTML but fits inside gradio forms"""

    def get_block_name(self):
        return "html"


class FormColorPicker(FormComponent, gr.ColorPicker):
    """Same as gr.ColorPicker but fits inside gradio forms"""

    def get_block_name(self):
        return "colorpicker"


class DropdownMulti(FormComponent, gr.Dropdown):
    """Same as gr.Dropdown but always multiselect"""
    def __init__(self, **kwargs):
        super().__init__(multiselect=True, **kwargs)

    def get_block_name(self):
        return "dropdown"


class DropdownEditable(FormComponent, gr.Dropdown):
    """Same as gr.Dropdown but allows editing value"""
    def __init__(self, **kwargs):
        super().__init__(allow_custom_value=True, **kwargs)

    def get_block_name(self):
        return "dropdown"


class InputAccordion(gr.Checkbox):
    """A gr.Accordion that can be used as an input - returns True if open, False if closed.

    Actually just a hidden checkbox, but creates an accordion that follows and is followed by the state of the checkbox.
    """

    global_index = 0

    def __init__(self, value=True, **kwargs):
        self.accordion_id = kwargs.get('elem_id')
        if self.accordion_id is None:
            self.accordion_id = f"input-accordion-{InputAccordion.global_index}"
            InputAccordion.global_index += 1

        # Gradio 5 drops `visible=False` components from the DOM; the checkbox that carries
        # the accordion state still has to exist for inputAccordion.js, so keep it rendered.
        kwargs_checkbox = {
            **kwargs,
            "elem_id": f"{self.accordion_id}-checkbox",
            "visible": "hidden",
        }
        super().__init__(value, **kwargs_checkbox)

        # Gradio 5 rebuilds a component outside the Blocks context to turn `gr.update(...)`
        # into a postprocessed value; event registration is only valid while building the UI.
        if Context.block is not None:
            self.change(fn=None, js=ui_js.input_accordion_checked(self.accordion_id), inputs=[self])

        kwargs_accordion = {
            **kwargs,
            "elem_id": self.accordion_id,
            "label": kwargs.get('label', 'Accordion'),
            "elem_classes": ['input-accordion'],
            "open": value,
        }
        self.accordion = gr.Accordion(**kwargs_accordion)

    def extra(self):
        """Allows you to put something into the label of the accordion.

        Use it like this:

        ```
        with InputAccordion(False, label="Accordion") as acc:
            with acc.extra():
                FormHTML(value="hello", min_width=0)

            ...
        ```
        """

        return gr.Column(elem_id=self.accordion_id + '-extra', elem_classes='input-accordion-extra', min_width=0)

    def __enter__(self):
        self.accordion.__enter__()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.accordion.__exit__(exc_type, exc_val, exc_tb)

    def get_block_name(self):
        return "checkbox"

