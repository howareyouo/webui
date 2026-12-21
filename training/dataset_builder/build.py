"""Candidate collection and the download/filter/save loop behind build_dataset.py."""

import argparse
import csv
import os
import re

from PIL import Image

from .source_config import DEFAULT_TERMS, HEADERS, NAVER_HEADERS, SOURCE_HEADERS
from .face_ops import detect_faces, face_pose, make_detector, make_pose_checker
from .image_ops import ahash, contact_sheet, hamming, sharpness, square_crop
from .download import fetch_image
from .sources import AGGREGATORS, ALL_SOURCES, dispatch
from .sources.getty import collect_cdp, collect_direct, collect_getty, collect_html
from .sources.naver import naver_proxy_url
from .text_utils import qdisp

SOURCE_CHOICES = ["auto", "all", "getty", "direct", "cdp", "html", "bing",
                  "naver", "yandex", "theplace", "360", "wikimedia",
                  "daum", "yahoojp", "vnexpress", "popbela", "idntimes"]


def collect(args):
    phrase = args.phrase.replace("+", " ").strip()
    extra = [q.strip() for q in (args.queries or "").split(",") if q.strip()]
    queries = list(dict.fromkeys([phrase] + extra))
    terms = tuple(t.strip() for t in args.terms.split(",") if t.strip()) if args.terms else DEFAULT_TERMS
    cap = args.count * 4

    if args.source == "auto":
        order = list(AGGREGATORS)
    elif args.source == "all":
        order = list(ALL_SOURCES)
    else:
        order = [args.source]

    uniq = {}
    for name in order:
        print(f"[collect] source: {name}")
        if name == "getty":
            found = collect_getty(args, phrase)
        elif name == "direct":
            found = collect_direct(phrase, args.pages)
        elif name == "cdp":
            try:
                found = collect_cdp(phrase, args.cdp, args.scroll, args.pages)
            except Exception as e:  # noqa: BLE001 - driver may raise anything
                print(f"[cdp] unavailable: {e}")
                found = []
        elif name == "html":
            if not args.html:
                raise SystemExit("--source html needs --html PATH")
            found = collect_html(args.html)
        else:
            found = dispatch(name, phrase, queries, args.pages, cap, terms)
        before = len(uniq)
        for key, url in found:
            uniq.setdefault(key, (url, name))
        print(f"[collect] {name}: +{len(uniq) - before}, {len(uniq)} candidates total")

    print(f"[collect] {len(uniq)} unique candidates from {len(order)} source(s): {', '.join(order)}")
    return [(key, url, name) for key, (url, name) in uniq.items()]


def main():
    ap = argparse.ArgumentParser(description="Download celebrity photos from several image sources and build a face dataset.")
    ap.add_argument("phrase", help="search name, e.g. 'krystal jung' or krystal+jung")
    ap.add_argument("--out", required=True, help="output dataset directory")
    ap.add_argument("--source", default="auto", choices=SOURCE_CHOICES)
    ap.add_argument("--queries",
                    help="comma separated extra search names for the same person (e.g. Hangul name)")
    ap.add_argument("--html", help="saved Getty search page for --source html")
    ap.add_argument("--cdp", default="http://127.0.0.1:9222", help="Chrome remote debugging endpoint")
    ap.add_argument("--scroll", type=int, default=6, help="scroll steps for --source cdp")
    ap.add_argument("--pages", type=int, default=2,
                    help="pages per query: Getty &page=N, 360 sn offset, Daum page=N, "
                         "Yahoo Japan b offset, bing result pages")
    ap.add_argument("--terms",
                    help="comma separated extra words appended to the phrase for --source bing")
    ap.add_argument("--count", type=int, default=100, help="number of accepted images")
    ap.add_argument("--pad", type=float, default=1.7, help="crop side = face size * pad")
    ap.add_argument("--size", type=int, default=512, help="output square size")
    ap.add_argument("--min-face", type=int, default=70, help="minimum face pixel size")
    ap.add_argument("--min-src", type=int, default=400, help="minimum source image side (px)")
    ap.add_argument("--min-sharp", type=float, default=6.0,
                    help="minimum Laplacian variance of the crop; 0 disables")
    ap.add_argument("--max-yaw", type=float, default=45.0,
                    help="skip faces turned further than this many degrees; 0 disables the check")
    ap.add_argument("--pose-model", default="buffalo_s", choices=["buffalo_s", "buffalo_l", "off"],
                    help="InsightFace model used for the yaw check")
    ap.add_argument("--shift", type=float, default=0.0, help="crop centre offset in crop widths (negative = up)")
    ap.add_argument("--allow-multi-face", action="store_true", help="keep photos with several large faces")
    ap.add_argument("--no-dedupe", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    detector = make_detector()
    pose_app = make_pose_checker(args.pose_model) if args.max_yaw > 0 else None

    existing = sorted(
        (os.path.join(args.out, f) for f in os.listdir(args.out)
         if re.fullmatch(r"\d{3,}\.jpg", f, re.IGNORECASE)),
        key=lambda p: int(os.path.splitext(os.path.basename(p))[0]))

    hashes = []
    for p in existing:
        try:
            hashes.append(ahash(Image.open(p).convert("RGB")))
        except (OSError, ValueError):
            pass

    review_dir = os.path.join(args.out, "_review")
    sources_path = os.path.join(review_dir, "sources.csv")
    os.makedirs(review_dir, exist_ok=True)
    sources = []
    if os.path.exists(sources_path):
        with open(sources_path, newline="", encoding="utf-8") as f:
            sources = [tuple(row) for row in csv.reader(f)][1:]
    else:
        with open(sources_path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["file", "source_url", "asset_id"])

    saved = list(existing)
    present = {os.path.basename(p) for p in existing}
    dropped = {(row[1], row[2]) for row in sources if row[0] not in present}
    if dropped:
        print(f"[resume] {len(dropped)} quarantined assets will be skipped")
    next_index = max([int(os.path.splitext(os.path.basename(p))[0]) for p in existing], default=0) + 1
    if existing:
        print(f"[resume] {len(existing)} images already present, target {args.count}")

    candidates = collect(args)
    print(f"[collect] {len(candidates)} candidate assets")

    tried = 0
    for asset_id, url, src in candidates:
        if len(saved) >= args.count:
            break
        if (url, asset_id) in dropped:
            continue
        tried += 1
        headers = SOURCE_HEADERS.get(src, HEADERS)
        im = fetch_image(url, headers, args.min_src)
        if im is None and src == "naver":
            im = fetch_image(naver_proxy_url(url), NAVER_HEADERS, args.min_src)
        if im is None:
            print(f"[skip] download failed [{src}] {qdisp(str(asset_id))}")
            continue
        faces = detect_faces(im, detector)
        if not faces:
            print(f"[skip] no face [{src}] {qdisp(str(asset_id))}")
            continue
        big_faces = [f for f in faces if max(f[0], f[1]) >= args.min_face]
        if not big_faces:
            print(f"[skip] face too small [{src}] {qdisp(str(asset_id))}")
            continue
        if len(big_faces) > 1 and not args.allow_multi_face:
            print(f"[skip] {len(big_faces)} faces [{src}] {qdisp(str(asset_id))}")
            continue
        if pose_app is not None:
            pose = face_pose(pose_app, im)
            if pose is None:
                print(f"[skip] insightface found no face [{src}] {qdisp(str(asset_id))}")
                continue
            yaw, count = pose
            if count > 1 and not args.allow_multi_face:
                print(f"[skip] {count} faces (insightface) [{src}] {qdisp(str(asset_id))}")
                continue
            if yaw > args.max_yaw:
                print(f"[skip] yaw {yaw:.0f} deg [{src}] {qdisp(str(asset_id))}")
                continue
        crop = square_crop(im, big_faces[0], args.pad, args.size, args.shift)
        if args.min_sharp > 0:
            sharp = sharpness(crop)
            if sharp < args.min_sharp:
                print(f"[skip] soft {sharp:.1f} [{src}] {qdisp(str(asset_id))}")
                continue
        h = ahash(crop)
        if not args.no_dedupe and any(hamming(h, old) <= 5 for old in hashes):
            print(f"[skip] near-duplicate [{src}] {qdisp(str(asset_id))}")
            continue
        hashes.append(h)
        name = f"{next_index:03d}.jpg"
        next_index += 1
        crop.save(os.path.join(args.out, name), "JPEG", quality=95)
        saved.append(os.path.join(args.out, name))
        sources.append((name, url, asset_id))
        with open(sources_path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([name, url, asset_id])
        print(f"[{len(saved):3d}/{args.count}] {name} <- [{src}] {qdisp(str(asset_id))} {im.width}x{im.height}")

    with open(sources_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "source_url", "asset_id"])
        writer.writerows(sources)

    sheet_path = os.path.join(review_dir, "contact_sheet.jpg")
    contact_sheet(saved, sheet_path)

    print(f"\ntried {tried} assets, saved {len(saved)} images to {args.out}")
    if saved:
        print(f"contact sheet: {sheet_path}")
    if len(saved) < args.count:
        print("fewer images than requested; add --queries / --pages or try another --source")
