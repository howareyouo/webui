"""Adapter between Option values and Gradio setting components."""

import gradio as gr

from modules import shared, ui_common
from modules.shared import opts
from modules.ui_components import FormRow


def get_value_for_setting(key):
    value = getattr(opts, key)

    info = opts.data_labels[key]
    args = info.component_args() if callable(info.component_args) else info.component_args or {}
    args = {k: v for k, v in args.items() if k not in {'precision'}}

    return gr.update(value=value, **args)


def apply_setting(key, value):
    """Stores one setting value in opts and returns the component update for it.

    Returns None when the value has the wrong type for the setting.
    """
    if not opts.same_type(value, opts.data_labels[key].default):
        return None

    if value is None or not opts.set(key, value):
        return gr.update(value=getattr(opts, key))

    opts.save(shared.config_filename)

    return get_value_for_setting(key)


def create_setting_component(key, is_quicksettings=False):
    def fun():
        return opts.data[key] if key in opts.data else opts.data_labels[key].default

    info = opts.data_labels[key]

    args = info.component_args() if callable(info.component_args) else info.component_args

    comp = info.component
    if comp is None:
        raise Exception(f'bad options item type: {type(info.default)} for key {key}: pass component= to OptionInfo or use a str/int/float/bool default')

    elem_id = f"setting_{key}"

    def build():
        return comp(label=info.label, value=fun(), elem_id=elem_id, **(args or {}))

    if info.refresh is None:
        return build()

    if is_quicksettings:
        res = build()
        ui_common.create_refresh_button(res, info.refresh, info.component_args, f"refresh_{key}")
        return res

    with FormRow():
        res = build()
        ui_common.create_refresh_button(res, info.refresh, info.component_args, f"refresh_{key}")

    return res
