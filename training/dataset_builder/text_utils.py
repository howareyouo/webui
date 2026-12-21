"""String helpers shared by the collectors."""

import html as htmlmod

from .source_config import WIKI_THUMB_RE


def qdisp(q):
    """ASCII-safe query label for consoles whose stdout is not UTF-8."""
    return q.encode("ascii", "backslashreplace").decode("ascii")


def clean_html(text):
    """Undo HTML entities and JSON escaping before regex extraction."""
    return htmlmod.unescape(text).replace("\\/", "/")


def upgrade_wikimedia(url):
    url = url.replace("//thumb.wikimedia.org/", "//upload.wikimedia.org/")
    m = WIKI_THUMB_RE.match(url)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    return url


def strip_query(url):
    """Source URLs carry crop/resize params in the query; the bare path is the original."""
    return url.split("?", 1)[0].replace("&amp;", "&")
