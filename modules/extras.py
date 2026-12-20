"""Compatibility forwards for callers importing `modules.extras`.

The PNG Info and checkpoint-merge implementations live in `modules.pnginfo`
and `modules.model_merger`; this module resolves them lazily so existing
imports keep working.
"""

import importlib

_exports = {
    "run_pnginfo": "modules.pnginfo",
    "create_config": "modules.model_merger",
    "checkpoint_dict_skip_on_merge": "modules.model_merger",
    "to_half": "modules.model_merger",
    "read_metadata": "modules.model_merger",
    "run_modelmerger": "modules.model_merger",
}

__all__ = list(_exports)


def __getattr__(name):
    module_name = _exports.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(module_name), name)
    globals()[name] = value
    return value
