"""Bing Images, which indexes Getty editorial files."""

import html as htmlmod
import json
import re
import time
import urllib.parse

import requests

from ..source_config import BING_ASYNC, CDN_RE, C_RE, DEFAULT_TERMS, UA
from ..text_utils import clean_html


def collect_bing(phrase, pages, cap, terms=DEFAULT_TERMS):
    """Bing indexes Getty editorial files; each result carries signed media.gettyimages.com urls."""
    queries = [urllib.parse.quote_plus(phrase)]
    queries += [urllib.parse.quote_plus(f"{phrase} {t}") for t in terms]
    seen = {}
    for query in queries:
        if len(seen) >= cap:
            break
        referer = {"User-Agent": UA, "Referer": "https://www.bing.com/images/search?q=" + query}
        for page in range(max(1, pages)):
            url = BING_ASYNC.format(q=query, first=page * 35)
            try:
                r = requests.get(url, headers=referer, timeout=25)
            except requests.RequestException as e:
                print(f"[bing] request failed: {e}")
                break
            if r.status_code != 200:
                print(f"[bing] HTTP {r.status_code}, next query")
                break
            text = clean_html(r.text)
            before = len(seen)
            for block in re.findall(r'm="(\{.*?\})"', text):
                try:
                    meta = json.loads(htmlmod.unescape(block))
                except ValueError:
                    continue
                murl = meta.get("murl") or ""
                hit = CDN_RE.search(murl)
                if not hit:
                    continue
                asset_id = hit.group(1)
                if C_RE.search(murl):
                    seen.setdefault(asset_id, murl)
                elif meta.get("turl"):
                    seen.setdefault(asset_id, meta["turl"])
            print(f"[bing] {query} page {page + 1}: +{len(seen) - before}, {len(seen)} assets")
            if len(seen) == before or len(seen) >= cap:
                break
            time.sleep(1)
    return list(seen.items())
