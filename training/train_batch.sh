#!/usr/bin/env bash
# Batch textual-inversion training using the existing v1.5 recipe
# (the *_v8 / lr0.004 / 150 steps runs). Each run writes a NEW versioned
# embedding and uses --no-overwrite, so existing .pt files are never replaced.
#
# Run:   bash training/train_batch.sh
# Tweak the recipe vars below before a full batch run.
set -euo pipefail
cd "$(dirname "$0")/.."

PY=venv/Scripts/python.exe
VECTORS=8
STEPS=150
LR=0.004
BATCH=3
GRAD=8

run () {  # $1 = new embedding name (versioned), $2 = dataset dir under training/datasets/
  echo "=== training '$1' from training/datasets/$2  (vec=$VECTORS steps=$STEPS lr=$LR batch=$BATCH grad=$GRAD) ==="
  "$PY" training/train_embedding.py \
    --name "$1" --data "training/datasets/$2" \
    --vectors "$VECTORS" --steps "$STEPS" --lr "$LR" \
    --batch-size "$BATCH" --gradient-step "$GRAD" \
    --no-overwrite
}

# --- People that still need a v1.5 embedding ---
# krystal_jung: 292-image full set (validation run first)
run krystal_jung_292_v8    krystal_jung
# krysten_ritter: 91-image full set (only the 24-image subset was trained before)
run krysten_ritter_91_v8   krysten_ritter
# lalisa_manobal: 120-image full set (only the 24-image subset was trained before)
run lalisa_manobal_120_v8  lalisa_manobal

# --- Optional larger pools (uncomment if you want them) ---
# run krystal_jung_gettyimages_135_v8  krystal_jung_gettyimages
# run krystal_jung_new_42_v8           krystal_jung_new
# run lalisa_manobal_gettyimages_95_v8 lalisa_manobal_gettyimages

# Tip: to compare vector counts, add a variant line, e.g.
# run krystal_jung_292_v4    krystal_jung   # then run with VECTORS=4
