"""Image download with the size limits the build loop relies on."""

import io

import requests
from PIL import Image, ImageOps

from .source_config import HEADERS


def fetch_image(url, headers=None, min_side=0, timeout=25):
    try:
        r = requests.get(url, headers=headers or HEADERS, timeout=timeout)
    except requests.RequestException:
        return None
    if r.status_code != 200 or not (10_000 <= len(r.content) <= 20_000_000):
        return None
    try:
        im = Image.open(io.BytesIO(r.content))
        im.load()
        im = ImageOps.exif_transpose(im).convert("RGB")
    except (OSError, ValueError):
        return None
    w, h = im.size
    if min(w, h) < max(min_side, 300) or not (0.5 <= w / h <= 2.0):
        return None
    return im
