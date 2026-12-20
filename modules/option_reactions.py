"""Reactions to Option changes: an ordered registry dispatched by Options.set.

A reaction registers against a setting key instead of occupying the single
``onchange`` slot on OptionInfo, so several modules can react to the same key
without overwriting one another. ``Options.set`` runs the reactions first-to-last
and rolls the option back if any of them raises, keeping the previous
single-callback semantics. ``Options.onchange`` is the compatibility facade.
"""

_reactions: dict = {}


def register(key, func):
    """Add a reaction for the setting `key`; reactions run in registration order."""
    _reactions.setdefault(key, []).append(func)
    return func


def reactions(key):
    """The reactions registered for `key`, in the order they will run."""
    return list(_reactions.get(key, ()))


def dispatch(key):
    """Run every reaction registered for `key`; the first exception propagates to the caller."""
    for func in _reactions.get(key, ()):
        func()
