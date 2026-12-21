"""Wikimedia Commons API (clean but few photos per person)."""

import time

import requests

from ..source_config import WIKI_API, WIKI_HEADERS
from ..text_utils import qdisp


def collect_wikimedia(queries, cap):
    seen = {}
    for q in queries:
        if len(seen) >= cap:
            break
        params = {
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": q, "gsrnamespace": 6, "gsrlimit": 20,
            "prop": "imageinfo", "iiprop": "url|size", "iiurlwidth": 1600,
        }
        try:
            r = requests.get(WIKI_API, params=params, headers=WIKI_HEADERS, timeout=25)
        except requests.RequestException as e:
            print(f"[wikimedia] request failed: {e}")
            continue
        if r.status_code != 200:
            print(f"[wikimedia] HTTP {r.status_code} for '{qdisp(q)}'")
            continue
        try:
            reply = r.json()
        except ValueError:
            print(f"[wikimedia] non-JSON reply for '{qdisp(q)}'")
            continue
        if "error" in reply:
            print(f"[wikimedia] API error: {reply['error'].get('code')}")
            continue
        pages = (reply.get("query") or {}).get("pages") or {}
        before = len(seen)
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            width = info.get("width") or 0
            url = info.get("url") or info.get("thumburl") or ""
            if width < 400 or not url.lower().split("?")[0].endswith((".jpg", ".jpeg", ".png")):
                continue
            seen.setdefault(url, url)
        print(f"[wikimedia] '{qdisp(q)}': +{len(seen) - before}, {len(seen)} urls")
        time.sleep(1)
    return list(seen.items())
