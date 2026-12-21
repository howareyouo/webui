"""Getty editorial search: direct HTTP, saved HTML, or Chrome over CDP."""

import json
import re
import time
import urllib.parse
import urllib.request

import requests

from ..source_config import CDN_RE, C_RE, GETTY_HOST, HEADERS, PAGE_LINK_RE, SEARCH_PATH, SIZE_RE


def search_url(phrase, page=1):
    params = {
        "family": "editorial",
        "sort": "mostpopular",
        "numberofpeople": "one",
        "phrase": phrase,
    }
    if page > 1:
        params["page"] = page
    return f"{GETTY_HOST}{SEARCH_PATH}?{urllib.parse.urlencode(params)}"


def count_pages_links(text):
    """Number of distinct page numbers offered by the gallery footer pagination."""
    nav = PAGE_LINK_RE.search(text)
    numbers = {int(n) for n in re.findall(r"[?&]page=(\d+)", nav.group(0) if nav else text)}
    return max(numbers) if numbers else 1


def extract_cdn_urls(text):
    """Collect (asset_id, url) pairs from page source, keeping the largest signed variant."""
    best = {}
    for m in CDN_RE.finditer(text):
        asset_id = m.group(1)
        url = m.group(0).replace("\\/", "/").replace("&amp;", "&")
        if not C_RE.search(url):
            continue
        size = SIZE_RE.search(url)
        area = (int(size.group(1)) * int(size.group(2))) if size else 0
        if asset_id not in best or area > best[asset_id][0]:
            best[asset_id] = (area, url)
    return [(asset_id, url) for asset_id, (area, url) in best.items()]


def collect_direct(phrase, pages):
    found = []
    for page in range(1, max(1, pages) + 1):
        url = search_url(phrase, page)
        try:
            r = requests.get(url, headers=HEADERS, timeout=25)
        except requests.RequestException as e:
            print(f"[direct] request failed: {e}")
            break
        if r.status_code != 200:
            print(f"[direct] HTTP {r.status_code} for {url}")
            break
        if "Just a moment" in r.text or "you have been blocked" in r.text:
            print("[direct] blocked by Cloudflare")
            break
        page_hits = extract_cdn_urls(r.text)
        print(f"[direct] page {page}: {len(page_hits)} assets (pagination offers {count_pages_links(r.text)} pages)")
        found.extend(page_hits)
        if not page_hits:
            break
        time.sleep(1)
    return found


def collect_html(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    found = extract_cdn_urls(text)
    print(f"[html] {len(found)} assets in {path} (pagination offers {count_pages_links(text)} pages;"
          f" save those pages too for more)")
    return found


def cdp_call(ws, msg_id, method, params=None):
    ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
    while True:
        reply = json.loads(ws.recv(timeout=40))
        if reply.get("id") == msg_id:
            return reply


def cdp_eval(ws, msg_id, expression):
    res = cdp_call(ws, msg_id, "Runtime.evaluate", {
        "expression": expression, "returnByValue": True, "awaitPromise": True})
    return (res.get("result") or {}).get("result", {}).get("value")


def collect_cdp(phrase, cdp, scrolls, pages):
    from websockets.sync.client import connect

    targets = json.load(urllib.request.urlopen(cdp.rstrip("/") + "/json", timeout=5))
    page_targets = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
    if not page_targets:
        print("[cdp] no page target; start Chrome with --remote-debugging-port")
        return []
    ws = connect(page_targets[0]["webSocketDebuggerUrl"])
    msg_id = 0
    seen = {}
    try:
        msg_id += 1
        cdp_call(ws, msg_id, "Page.enable")
        for page in range(1, max(1, pages) + 1):
            msg_id += 1
            cdp_call(ws, msg_id, "Page.navigate", {"url": search_url(phrase, page)})
            time.sleep(6)
            for _ in range(max(1, scrolls)):
                msg_id += 1
                cdp_eval(ws, msg_id, "window.scrollBy(0, document.body.scrollHeight); 1")
                time.sleep(1.5)
            html = cdp_eval(ws, msg_id, "document.documentElement.outerHTML") or ""
            here = cdp_eval(ws, msg_id, "location.href") or ""
            before = len(seen)
            for asset_id, url in extract_cdn_urls(html):
                seen.setdefault(asset_id, url)
            imgs = cdp_eval(ws, msg_id, "JSON.stringify(Array.from(document.images).map(i => i.currentSrc || i.src))") or "[]"
            for src in json.loads(imgs):
                for asset_id, url in extract_cdn_urls(src):
                    seen.setdefault(asset_id, url)
            print(f"[cdp] page {page} at {here}: +{len(seen) - before}, {len(seen)} assets"
                  f" (pagination offers {count_pages_links(html)} pages)")
            if len(seen) == before:
                break
    finally:
        ws.close()
    return list(seen.items())


def collect_getty(args, phrase):
    found = collect_direct(phrase, args.pages)
    if not found:
        try:
            found = collect_cdp(phrase, args.cdp, args.scroll, args.pages)
        except Exception as e:  # noqa: BLE001 - driver may raise anything
            print(f"[cdp] unavailable: {e}")
            found = []
    if not found and args.html:
        found = collect_html(args.html)
    return found
