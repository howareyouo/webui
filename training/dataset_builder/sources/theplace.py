"""ThePlace (theplace-2.com) celebrity galleries (page=N paging, ~36 photos/page).

Site search maps a name to a gallery slug; the gallery pages list 400px
thumbnails whose original is the same path under /storage/ without the
-gthumb- suffix. Original URLs are derived from thumbnails, so no extra pic
page requests are needed.
"""

import re
import time

import requests

from ..source_config import (
    THEPLACE_GALLERY,
    THEPLACE_HEADERS,
    THEPLACE_HOST,
    THEPLACE_ITEM_RE,
    THEPLACE_SEARCH,
    THEPLACE_THUMB_SUFFIX_RE,
)
from ..text_utils import clean_html, qdisp


def _get(url, params=None):
    for attempt in range(3):
        try:
            return requests.get(url, params=params, headers=THEPLACE_HEADERS, timeout=25)
        except requests.RequestException as e:
            if attempt == 2:
                print(f"[theplace] request failed: {e}")
                return None
            time.sleep(2)
    return None


def _norm(text):
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def _find_gallery(query):
    r = _get(THEPLACE_SEARCH, {"q": query})
    if r is None:
        return None
    if r.status_code != 200:
        print(f"[theplace] HTTP {r.status_code} for '{qdisp(query)}'")
        return None
    counts = {}
    for slug, _pid, _thumb in THEPLACE_ITEM_RE.findall(clean_html(r.text)):
        counts[slug] = counts.get(slug, 0) + 1
    want = _norm(query)
    if not want or not counts:
        return None
    ranked = sorted(counts.items(), key=lambda kv: -kv[1])
    for slug, _n in ranked:
        base = re.sub(r"-md\d+$", "", slug)
        if _norm(base) == want:
            return slug
    for slug, _n in ranked:
        base = re.sub(r"-md\d+$", "", slug)
        if want and _norm(base).startswith(want):
            return slug
    return None


def collect_theplace(queries, pages, cap):
    seen = {}
    for q in queries:
        if len(seen) >= cap:
            break
        slug = _find_gallery(q)
        if not slug:
            print(f"[theplace] no gallery for '{qdisp(q)}'")
            continue
        for page in range(max(1, pages)):
            if len(seen) >= cap:
                break
            params = {"page": page + 1} if page else None
            r = _get(f"{THEPLACE_GALLERY}/{slug}", params)
            if r is None:
                break
            if r.status_code != 200:
                print(f"[theplace] HTTP {r.status_code} for '{qdisp(q)}' page {page + 1}")
                break
            before = len(seen)
            for _slug, pid, thumb in THEPLACE_ITEM_RE.findall(clean_html(r.text)):
                base = THEPLACE_THUMB_SUFFIX_RE.sub("", thumb)
                url = THEPLACE_HOST + base.replace("/cache/storage/", "/storage/")
                seen.setdefault(pid, url)
            print(f"[theplace] '{qdisp(q)}' {slug} page {page + 1}: "
                  f"+{len(seen) - before}, {len(seen)} assets")
            if len(seen) == before:
                break
            time.sleep(1)
    return list(seen.items())
