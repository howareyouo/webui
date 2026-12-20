"""The Tab element-id table shared with javascript/uiIds.js.

javascript/uiIds.js owns the table literal; this module parses the same file so a
Python ``elem_id=`` and a JS selector cannot drift apart. Renaming an element is a
one-line change in the JS table; ``test/test_ui_ids.py`` asserts the resolutions.
"""

import json
import re
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

_TABLE_PATH = Path(__file__).resolve().parent.parent / "javascript" / "uiIds.js"
_TABLE_RE = re.compile(r"var UI_IDS_TABLE = (\{.*?\});", re.DOTALL)


@lru_cache(maxsize=1)
def table():
    """The raw id table parsed from javascript/uiIds.js; templates contain `<tab>`."""
    match = _TABLE_RE.search(_TABLE_PATH.read_text(encoding="utf-8"))
    if not match:
        raise RuntimeError("UI_IDS_TABLE not found in javascript/uiIds.js")
    return json.loads(match.group(1))


def tab(tabname):
    """Element ids for one Tab, as attributes: ``tab("txt2img").gallery``."""
    return SimpleNamespace(**{key: template.replace("<tab>", tabname) for key, template in table().items()})
