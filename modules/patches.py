from collections import defaultdict


def patch(key, obj, field, replacement):
    """Replaces a function in a module or a class.

    Also stores the original function in this module, possible to be retrieved via original(key, obj, field).
    If the function is already replaced by this caller (key), an exception is raised -- use undo() before that.

    If obj has no attribute field at all (a module that only uses a builtin name, such as print), the stored
    original is None, and undo() removes the attribute again.

    Arguments:
        key: identifying information for who is doing the replacement. You can use __name__.
        obj: the module or the class
        field: name of the function as a string
        replacement: the new function

    Returns:
        the original function
    """

    patch_key = (obj, field)
    if patch_key in originals[key]:
        raise RuntimeError(f"patch for {field} is already applied")

    original_func = getattr(obj, field, None)
    originals[key][patch_key] = original_func

    setattr(obj, field, replacement)

    return original_func


def undo(key, obj, field):
    """Undoes the peplacement by the patch().

    If the function is not replaced, raises an exception.

    Arguments:
        key: identifying information for who is doing the replacement. You can use __name__.
        obj: the module or the class
        field: name of the function as a string

    Returns:
        Always None
    """

    patch_key = (obj, field)

    if patch_key not in originals[key]:
        raise RuntimeError(f"there is no patch for {field} to undo")

    original_func = originals[key].pop(patch_key)

    if original_func is None:
        delattr(obj, field)
    else:
        setattr(obj, field, original_func)

    return None


def original(key, obj, field):
    """Returns the original function for the patch created by the patch() function"""
    patch_key = (obj, field)

    return originals[key].get(patch_key, None)


class PatchSet:
    """A declared group of replacements that is installed and removed as a unit.

    Each target is an (obj, field, replacement) triple, where obj is the module or the class object itself.
    Keying the stored originals on the object rather than on its name is what keeps ldm and sgm -- which
    both have a class named CrossAttention and AttnBlock -- from overwriting each other's originals.

    install() and uninstall() are idempotent, so a set can wrap code that runs more than once (hijack on
    model reload, checkpointing add/remove) without storing an already-replaced function as an original.
    """

    def __init__(self, key, targets):
        self.key = key
        self.targets = list(targets)

    def install(self):
        for obj, field, replacement in self.targets:
            if (obj, field) not in originals[self.key]:
                patch(self.key, obj, field, replacement)

    def uninstall(self):
        for obj, field, _ in self.targets:
            if (obj, field) in originals[self.key]:
                undo(self.key, obj, field)


originals = defaultdict(dict)
