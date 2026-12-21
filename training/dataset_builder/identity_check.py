"""Identity consistency check behind check_identity.py."""

import argparse
import csv
import os

import numpy as np
from PIL import Image, ImageDraw
from insightface.app import FaceAnalysis

from .face_ops import INSIGHTFACE_ROOT


def load_embeddings(paths, app):
    embs = []
    for i, p in enumerate(paths, 1):
        img = np.asarray(Image.open(p).convert("RGB"))[:, :, ::-1]
        faces = app.get(img)
        if not faces:
            embs.append(None)
            print(f"[no face] {os.path.basename(p)}")
        else:
            face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
            embs.append(face.normed_embedding)
        if i % 10 == 0:
            print(f"[embed] {i}/{len(paths)}")
    return embs


def main():
    ap = argparse.ArgumentParser(description="Flag images whose face does not match the dataset majority.")
    ap.add_argument("dataset", help="dataset directory produced by build_dataset.py")
    ap.add_argument("--model", default="buffalo_s", choices=["buffalo_s", "buffalo_l"],
                    help="InsightFace model pack (buffalo_l is slower and more accurate)")
    ap.add_argument("--threshold", type=float, default=0.30,
                    help="cosine similarity to the medoid face below which an image is suspect")
    ap.add_argument("--det-thresh", type=float, default=0.5,
                    help="InsightFace detection confidence threshold; lower it to retry hard/profile faces")
    ap.add_argument("--quarantine", action="store_true",
                    help="move suspects to _review/suspects/ so A1111 will not train on them")
    args = ap.parse_args()

    review = os.path.join(args.dataset, "_review")
    os.makedirs(review, exist_ok=True)
    paths = sorted(
        (os.path.join(args.dataset, f) for f in os.listdir(args.dataset) if f.lower().endswith(".jpg")),
        key=lambda p: int(os.path.splitext(os.path.basename(p))[0]),
    )
    if not paths:
        raise SystemExit(f"no .jpg files in {args.dataset}")

    print(f"loading {args.model} ...")
    app = FaceAnalysis(name=args.model, root=INSIGHTFACE_ROOT, providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=-1, det_size=(640, 640), det_thresh=args.det_thresh)
    embs = load_embeddings(paths, app)

    valid = [(p, e) for p, e in zip(paths, embs) if e is not None]
    if len(valid) < 2:
        raise SystemExit("need at least two detectable faces to compare")

    e = np.stack([x for _, x in valid])
    s = e @ e.T
    np.fill_diagonal(s, -1.0)
    medoid = int(np.argmax(s.mean(axis=1)))
    sim = e @ e[medoid]

    sim_by_path = {}
    j = 0
    for p, x in zip(paths, embs):
        if x is not None:
            sim_by_path[p] = float(sim[j])
            j += 1

    vals = np.array(list(sim_by_path.values()))
    print(f"\n{len(paths)} images, {len(valid)} faces, threshold {args.threshold}")
    print("similarity percentiles: " + ", ".join(
        f"p{q}={np.percentile(vals, q):.3f}" for q in (0, 5, 10, 25, 50, 75, 100)))

    order = sorted(sim_by_path.items(), key=lambda kv: kv[1])
    print("lowest:")
    for p, v in order[:10]:
        print(f"  {v:.3f} {os.path.basename(p)}")

    suspects = [(p, sim_by_path.get(p)) for p in paths
                if sim_by_path.get(p) is None or sim_by_path[p] < args.threshold]

    with open(os.path.join(review, "identity_scores.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "similarity_to_medoid"])
        for p in paths:
            v = sim_by_path.get(p)
            writer.writerow([os.path.basename(p), "" if v is None else f"{v:.4f}"])
    with open(os.path.join(review, "suspects.txt"), "w", encoding="utf-8") as f:
        for p, v in suspects:
            f.write(f"{os.path.basename(p)}\t{'' if v is None else f'{v:.3f}'}\n")

    thumb, cols = 240, 6
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb, rows * thumb), "black")
    draw = ImageDraw.Draw(sheet)
    suspect_paths = {p for p, _ in suspects}
    for i, p in enumerate(paths):
        x, y = (i % cols) * thumb, (i // cols) * thumb
        sheet.paste(Image.open(p).convert("RGB").resize((thumb, thumb), Image.LANCZOS), (x, y))
        v = sim_by_path.get(p)
        ok = p not in suspect_paths
        draw.rectangle([x, y, x + thumb - 1, y + thumb - 1], outline="lime" if ok else "red", width=5)
        label = os.path.basename(p) + (" ?" if v is None else f" {v:.2f}")
        draw.text((x + 8, y + 8), label, fill="yellow")
    sheet_path = os.path.join(review, "identity_check.jpg")
    sheet.save(sheet_path, quality=90)

    print(f"\nsuspects: {len(suspects)}")
    print(f"sheet: {sheet_path}")
    if suspects:
        print("lowest 5: " + ", ".join(
            f"{os.path.basename(p)}={'?' if v is None else f'{v:.2f}'}" for p, v in suspects[:5]))

    if args.quarantine and suspects:
        qdir = os.path.join(review, "suspects")
        os.makedirs(qdir, exist_ok=True)
        for p, _ in suspects:
            os.replace(p, os.path.join(qdir, os.path.basename(p)))
        print(f"moved {len(suspects)} images to {qdir}")
