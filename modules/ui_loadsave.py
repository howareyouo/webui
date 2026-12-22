import json
import os

import gradio as gr

from modules import errors
from modules.ui_components import HIDDEN_CLASS, ToolButton, InputAccordion


def radio_choices(comp):  # gradio 3.41 changes choices from list of values to list of pairs
    return [x[0] if isinstance(x, tuple) else x for x in getattr(comp, 'choices', [])]


def check_tab_id(tab_id, children):
    tab_items = [e for e in children if isinstance(e, gr.TabItem)]
    if type(tab_id) == str:
        return tab_id in [t.id for t in tab_items]
    if type(tab_id) == int:
        return 0 <= tab_id < len(tab_items)
    return False


def check_dropdown(component, val):
    choices = radio_choices(component)
    if getattr(component, 'multiselect', False):
        return all(value in choices for value in val)
    return val in choices


_UNSET = object()


def coerce_saved_value(component, field, saved_value):
    """Adapts a value read from the defaults file to what the component expects.

    Returns `_UNSET` when the saved value cannot be used for this component.
    """
    if field != 'value':
        return saved_value

    if isinstance(component, gr.Textbox):  # due to an undesirable behavior of gr.Textbox, if you give it an int value instead of str, everything dies
        return str(saved_value)
    if isinstance(component, gr.Number):
        try:
            return float(saved_value)
        except ValueError:
            return _UNSET
    return saved_value


def persisted_fields(component):
    """Declares which fields of `component` are persisted as UI defaults.

    Returns tuples of `(target, field, condition, init_field)`: `target` is the object holding the
    attribute (usually the component, sometimes its inner accordion), and `condition`, when set,
    must accept the saved value for it to be applied.
    """

    if type(component) == InputAccordion:
        if hasattr(component, 'custom_script_source'):
            component.accordion.custom_script_source = component.custom_script_source
        fields = []
        if component.accordion.visible:
            fields.append((component.accordion, 'visible', None, None))
        fields.append((component, 'value', None, None))
        fields.append((component.accordion, 'value', None, None))
        return fields

    schema = _PERSISTED_FIELD_SCHEMAS.get(type(component))
    if schema is None:
        return []

    fields = []
    for entry in schema(component):
        field, condition, init_field = (tuple(entry) + (None, None))[:3]
        fields.append((component, field, condition, init_field))
    return fields


_PERSISTED_FIELD_SCHEMAS = {
    gr.Slider: lambda x: (('value',), ('minimum',), ('maximum',), ('step',)),
    gr.Radio: lambda x: (('value', lambda val: val in radio_choices(x)),),
    gr.Checkbox: lambda x: (('value',),),
    gr.Textbox: lambda x: (('value',),),
    gr.Number: lambda x: (('value',),),
    gr.Dropdown: lambda x: (('value', lambda val: check_dropdown(x, val), getattr(x, 'init_field', None)),),
    gr.Tabs: lambda x: (('selected', lambda val: check_tab_id(val, x.children)),),
}

_VISIBLE_PERSISTED_TYPES = [gr.Slider, gr.Radio, gr.Checkbox, gr.Textbox, gr.Number, gr.Dropdown, ToolButton, gr.Button]


def resolve_choice_value(component, new_value):
    """Maps an index returned by a Radio/Dropdown to its choice value; returns `_UNSET` when out of range."""
    choices = radio_choices(component)
    if isinstance(new_value, int) and choices:
        if new_value >= len(choices):
            return _UNSET

        new_value = choices[new_value]
        if isinstance(new_value, tuple):
            new_value = new_value[0]

    return new_value


def iter_changed_defaults(component_mapping, current_ui_settings, values):
    """
    given a dictionary with defaults from a file and current values from gradio elements, returns
    an iterator over tuples of values that are not the same between the file and the current;
    tuple contents are: path, old value, new value
    """

    for (path, component), new_value in zip(component_mapping.items(), values):
        old_value = current_ui_settings.get(path)

        new_value = resolve_choice_value(component, new_value)
        if new_value is _UNSET:
            continue

        if new_value == old_value:
            continue

        if old_value is None and new_value == '' or new_value == []:
            continue

        yield path, old_value, new_value


class UiLoadsave:
    """allows saving and restoring default values for gradio components"""

    def __init__(self, filename):
        self.filename = filename
        self.ui_settings = {}
        self.component_mapping = {}
        self.error_loading = False
        self.finalized_ui = False

        self.ui_defaults_view = None
        self.ui_defaults_apply = None
        self.ui_defaults_review = None

        try:
            self.ui_settings = self.read_from_file()
        except FileNotFoundError:
            pass
        except Exception as e:
            self.error_loading = True
            errors.display(e, "loading settings")

    def apply_field(self, path, component, obj, field, condition=None, init_field=None):
        key = f"{path}/{field}"

        if getattr(obj, 'custom_script_source', None) is not None:
            key = f"customscript/{obj.custom_script_source}/{key}"

        if getattr(obj, 'do_not_save_to_config', False):
            return

        saved_value = self.ui_settings.get(key, None)

        if isinstance(obj, gr.Accordion) and isinstance(component, InputAccordion) and field == 'value':
            field = 'open'

        if saved_value is None:
            self.ui_settings[key] = getattr(obj, field)
        elif condition and not condition(saved_value):
            pass
        else:
            saved_value = coerce_saved_value(obj, field, saved_value)
            if saved_value is _UNSET:
                return

            setattr(obj, field, saved_value)
            if init_field is not None:
                init_field(saved_value)

        if field == 'value' and key not in self.component_mapping:
            self.component_mapping[key] = obj

    def add_component(self, path, x):
        """adds component to the registry of tracked components"""

        assert not self.finalized_ui

        # `hidden()` components are hidden with `visible="hidden"` or a class, so a `visible`
        # default saved by an older version must not put them back on screen.
        if type(x) in _VISIBLE_PERSISTED_TYPES and x.visible is True and HIDDEN_CLASS not in (x.elem_classes or []):
            self.apply_field(path, x, x, 'visible')

        for target, field, condition, init_field in persisted_fields(x):
            self.apply_field(path, x, target, field, condition, init_field)

    def add_block(self, x, path=""):
        """adds all components inside a gradio block x to the registry of tracked components"""

        if hasattr(x, 'children'):
            if isinstance(x, gr.Tabs) and x.elem_id is not None:
                # Tabs element can't have a label, have to use elem_id instead
                self.add_component(f"{path}/Tabs@{x.elem_id}", x)
            for c in x.children:
                self.add_block(c, path)
        elif x.label is not None:
            self.add_component(f"{path}/{x.label}", x)
        elif isinstance(x, gr.Button) and x.value is not None:
            self.add_component(f"{path}/{x.value}", x)

    def read_from_file(self):
        with open(self.filename, "r", encoding="utf8") as file:
            return json.load(file)

    def write_to_file(self, current_ui_settings):
        with open(self.filename, "w", encoding="utf8") as file:
            json.dump(current_ui_settings, file, indent=4, ensure_ascii=False)

    def dump_defaults(self):
        """saves default values to a file unless the file is present and there was an error loading default values at start"""

        if self.error_loading and os.path.exists(self.filename):
            return

        self.write_to_file(self.ui_settings)

    def iter_changes(self, current_ui_settings, values):
        yield from iter_changed_defaults(self.component_mapping, current_ui_settings, values)

    def ui_view(self, *values):
        text = ["<table><thead><tr><th>Path</th><th>Old value</th><th>New value</th></tr></thead><tbody>"]

        for path, old_value, new_value in self.iter_changes(self.read_from_file(), values):
            if old_value is None:
                old_value = "<span class='ui-defaults-none'>None</span>"

            text.append(f"<tr><td>{path}</td><td>{old_value}</td><td>{new_value}</td></tr>")

        if len(text) == 1:
            text.append("<tr><td colspan=3>No changes</td></tr>")

        text.append("</tbody>")
        return "".join(text)

    def ui_apply(self, *values):
        num_changed = 0

        current_ui_settings = self.read_from_file()

        for path, _, new_value in self.iter_changes(current_ui_settings.copy(), values):
            num_changed += 1
            current_ui_settings[path] = new_value

        if num_changed == 0:
            return "No changes."

        self.write_to_file(current_ui_settings)

        return f"Wrote {num_changed} changes."

    def create_ui(self):
        """creates ui elements for editing defaults UI, without adding any logic to them"""

        gr.HTML(
            f"This page allows you to change default values in UI elements on other tabs.<br />"
            f"Make your changes, press 'View changes' to review the changed default values,<br />"
            f"then press 'Apply' to write them to {self.filename}.<br />"
            f"New defaults will apply after you restart the UI.<br />"
        )

        with gr.Row():
            self.ui_defaults_view = gr.Button(value='View changes', elem_id="ui_defaults_view", variant="secondary")
            self.ui_defaults_apply = gr.Button(value='Apply', elem_id="ui_defaults_apply", variant="primary")

        self.ui_defaults_review = gr.HTML("")

    def setup_ui(self):
        """adds logic to elements created with create_ui; all add_block class must be made before this"""

        assert not self.finalized_ui
        self.finalized_ui = True

        self.ui_defaults_view.click(fn=self.ui_view, inputs=list(self.component_mapping.values()), outputs=[self.ui_defaults_review])
        self.ui_defaults_apply.click(fn=self.ui_apply, inputs=list(self.component_mapping.values()), outputs=[self.ui_defaults_review])
