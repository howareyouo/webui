"""Yandex images, using the origUrl field (best quality tier, no usable paging)."""

import time

import requests

from ..source_config import YANDEX_HEADERS, YANDEX_RE, YANDEX_SEARCH
from ..text_utils import clean_html, qdisp, upgrade_wikimedia


def collect_yandex(queries, cap):
    seen = {}
    for q in queries:
        if len(seen) >= cap:
            break
        try:
            r = requests.get(YANDEX_SEARCH, params={"text": q, "p": 0},
                             headers=YANDEX_HEADERS, timeout=25)
        except requests.RequestException as e:
            print(f"[yandex] request failed: {e}")
            continue
        if r.status_code != 200:
            print(f"[yandex] HTTP {r.status_code} for '{qdisp(q)}'")
            continue
        text = clean_html(r.text)
        before = len(seen)
        for u in YANDEX_RE.findall(text):
            u = upgrade_wikimedia(u)
            if u.lower().split("?")[0].endswith((".jpg", ".jpeg", ".png")):
                seen.setdefault(u, u)
        print(f"[yandex] '{qdisp(q)}': +{len(seen) - before}, {len(seen)} urls")
        time.sleep(2)
    return list(seen.items())
