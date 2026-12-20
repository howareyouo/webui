"""Image quality, cropping, hashing and the review contact sheet."""

import os

import numpy as np
from PIL import Image, ImageDraw


def sharpness(im):
    g = np.asarray(im.convert("L"), dtype=np.float32)
    lap = (-4 * g + np.roll(g, 1, 0) + np.roll(g, -1, 0)
           + np.roll(g, 1, 1) + np.roll(g, -1, 1))
    return float(lap[1:-1, 1:-1].var())


def square_crop(im, face, pad, size, shift_y=0.0):
    fw, fh, cx, cy = face
    side = max(fw, fh) * pad
    w, h = im.size
    side = min(max(side, 160), min(w, h))
    cy = cy + shift_y * side
    x0 = min(max(0.0, cx - side / 2), w - side)
    y0 = min(max(0.0, cy - side / 2), h - side)
    box = (round(x0), round(y0), round(x0 + side), round(y0 + side))
    return im.crop(box).resize((size, size), Image.LANCZOS)


def ahash(im, n=8):
    px = np.asarray(im.convert("L").resize((n, n), Image.LANCZOS), dtype=np.float32)
    return (px > px.mean()).flatten()


def hamming(a, b):
    return int(np.count_nonzero(a != b))


def contact_sheet(paths, out_path, thumb=240, cols=6):
    if not paths:
        return
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb, rows * thumb), "black")
    draw = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGB").resize((thumb, thumb), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * thumb, (i // cols) * thumb))
        draw.text(((i % cols) * thumb + 6, (i // cols) * thumb + 6), os.path.basename(p), fill="yellow")
    sheet.save(out_path, quality=90)
