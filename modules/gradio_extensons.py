from functools import wraps

import gradio as gr

from modules import scripts, ui_tempdir, patches


def patch_component_meta_tooltip():
    """Gradio 5's ComponentMeta wraps every component __init__ in `updateable`,
    which forwards kwargs straight to the component's own __init__ (which rejects
    unknown kwargs like `tooltip`). Strip `tooltip` there and stash it on the
    instance so Component.__init__ / get_config can expose it as webui_tooltip."""

    import gradio.component_meta as component_meta

    if getattr(component_meta.updateable, "_webui_patched", False):
        return

    original_updateable = component_meta.updateable

    _accepted_kwargs = {}

    def updateable_with_tooltip(fn):
        wrapped = original_updateable(fn)

        @wraps(wrapped)
        def wrapper(*args, **kwargs):
            tooltip = kwargs.pop("tooltip", None)
            if tooltip is not None and args:
                args[0].webui_tooltip = tooltip
            if args:
                cls = type(args[0])
                accepted = _accepted_kwargs.get(cls)
                if accepted is None:
                    try:
                        import inspect as _inspect
                        params = _inspect.signature(cls.__init__).parameters
                        has_var_kw = any(p.kind == _inspect.Parameter.VAR_KEYWORD for p in params.values())
                        accepted = None if has_var_kw else set(params)
                    except (TypeError, ValueError):
                        accepted = None
                    _accepted_kwargs[cls] = accepted
                if accepted is not None:
                    for key in list(kwargs):
                        if key not in accepted:
                            kwargs.pop(key)
            return wrapped(*args, **kwargs)

        return wrapper

    updateable_with_tooltip._webui_patched = True
    component_meta.updateable = updateable_with_tooltip

    # re-wrap already-defined component classes: peel any existing updateable
    # wrapper to find the bare __init__, then wrap it with the tooltip-aware one.
    seen_classes = set()

    def rewrap(cls):
        if cls in seen_classes:
            return
        seen_classes.add(cls)
        init = cls.__dict__.get("__init__")
        if init is not None:
            if getattr(init, "_webui_tooltip_wrapped", False):
                pass
            elif hasattr(init, "__wrapped__"):
                bare = init
                while hasattr(bare, "__wrapped__"):
                    bare = bare.__wrapped__
                wrapped = updateable_with_tooltip(bare)
                wrapped._webui_tooltip_wrapped = True
                cls.__init__ = wrapped
        for sub in cls.__subclasses__():
            rewrap(sub)

    for obj in list(vars(gr.components).values()):
        if isinstance(obj, type) and issubclass(obj, gr.blocks.Block):
            rewrap(obj)
    for obj in list(vars(gr.blocks).values()):
        if isinstance(obj, type) and issubclass(obj, gr.blocks.Block):
            rewrap(obj)
    for attr in ("Textbox", "Number", "Slider", "Checkbox", "Radio", "Dropdown", "Image", "Gallery", "File"):
        cls = getattr(gr.components, attr, None)
        if cls is not None:
            rewrap(cls)

def add_classes_to_gradio_component(comp):
    """
    this adds gradio-* to the component for css styling (ie gradio-button to gr.Button), as well as some others
    """

    comp.elem_classes = [f"gradio-{comp.get_block_name()}", *(comp.elem_classes or [])]

    if getattr(comp, 'multiselect', False):
        comp.elem_classes.append('multiselect')

    if isinstance(comp, gr.Slider) and hasattr(comp, 'show_reset_button'):
        comp.show_reset_button = False


def run_before_component_hooks(comp, kwargs):
    if 'tooltip' in kwargs:
        comp.webui_tooltip = kwargs.pop('tooltip', None)
    elif not hasattr(comp, 'webui_tooltip'):
        comp.webui_tooltip = None

    if scripts.scripts_current is not None:
        scripts.scripts_current.before_component(comp, **kwargs)

    scripts.script_callbacks.before_component_callback(comp, **kwargs)


def run_after_component_hooks(comp, kwargs):
    add_classes_to_gradio_component(comp)

    scripts.script_callbacks.after_component_callback(comp, **kwargs)

    if scripts.scripts_current is not None:
        scripts.scripts_current.after_component(comp, **kwargs)


def Component_init(self, *args, **kwargs):
    run_before_component_hooks(self, kwargs)

    res = original_Component_init(self, *args, **kwargs)

    run_after_component_hooks(self, kwargs)

    return res


def BlockContext_init(self, *args, **kwargs):
    run_before_component_hooks(self, kwargs)

    res = original_BlockContext_init(self, *args, **kwargs)

    run_after_component_hooks(self, kwargs)

    return res


def Block_get_config(self):
    config = original_Block_get_config(self)

    for attr in ("elem_id", "elem_classes", "visible"):
        if attr not in config and hasattr(self, attr):
            config[attr] = getattr(self, attr)

    webui_tooltip = getattr(self, 'webui_tooltip', None)
    if webui_tooltip:
        config["webui_tooltip"] = webui_tooltip

    config.pop('example_inputs', None)

    return config


def Slider_preprocess(self, payload):
    if payload is None:
        return self.minimum
    return original_Slider_preprocess(self, payload)


def Blocks_get_config_file(self, *args, **kwargs):
    config = original_Blocks_get_config_file(self, *args, **kwargs)

    for comp_config in config["components"]:
        if "example_inputs" in comp_config:
            comp_config["example_inputs"] = {"serialized": []}

    return config


patch_component_meta_tooltip()

original_Component_init = patches.patch(__name__, obj=gr.components.Component, field="__init__", replacement=Component_init)
original_Block_get_config = patches.patch(__name__, obj=gr.blocks.Block, field="get_config", replacement=Block_get_config)
original_BlockContext_init = patches.patch(__name__, obj=gr.blocks.BlockContext, field="__init__", replacement=BlockContext_init)
original_Blocks_get_config_file = patches.patch(__name__, obj=gr.blocks.Blocks, field="get_config_file", replacement=Blocks_get_config_file)
original_Slider_preprocess = patches.patch(__name__, obj=gr.components.Slider, field="preprocess", replacement=Slider_preprocess)


ui_tempdir.install_ui_tempdir_override()
