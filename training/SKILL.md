---
name: celebrity-embedding
description: Given a person name, automatically build a dataset, run identity check, pick at least 32 images, train a Textual Inversion embedding and validate with samples, producing models/embeddings/<name>.pt.
whenToUse: User says "training/datasets/make an embedding for <name>", "use training to train a person", "start a celebrity embedding for X", or explicitly /skill:celebrity-embedding <name>
type: prompt
arguments:
  - celeb
  - name
  - queries
  - count
---

# Full-person Textual Inversion embedding workflow

Target person: `$celeb` (if empty, ask the user for a name first).
Embedding name: `$name` (if empty, use the lowercase snake_case of `celeb`, e.g. `krysten_ritter`).
Extra search names: `$queries` (optional, comma-separated). Target candidate count: `$count` (default 120 if empty).

Run all commands from the repo root, always using `venv/Scripts/python.exe`.
Recipe details and pitfalls are in `training/docs/training-guide.md`; other routes are in
`training/docs/training-recipes.md`. Read the "default recipe" and "pitfalls"
sections of `training-guide.md` before starting.

Variable conventions (used in later steps):
- `slug` = `$celeb` lowercased, spaces and hyphens replaced with `_`
- Candidate pool `training/datasets/<slug>`; curated set `training/datasets/<slug>_32`; logs `training/logs/<emb>`
- Final embedding `models/embeddings/<emb>.pt` (if it exists, pick another `--name` instead of overwriting)

## 0. Preparation and constraints

- Check GPU before training: `nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader`.
  If another training job is running, **do not kill it**; dataset building is CPU/network only and can run
  in parallel, wait for the GPU to be free before training.
- The training script detects a WebUI on 7860/7861 and waits up to 120 seconds; don't restart or close the
  user's WebUI, wait for them to close it or follow the script's prompt.
- Base model is fixed to the native `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors`, clip skip
  defaults to 1.
- Dataset building and training take minutes; run them in the background (with a log file), don't kill
  processes with short timeouts; long-running commands use `run_in_background` + `disable_timeout`.
  Without `disable_timeout` a background task is killed at 600 s, which also kills the training child
  mid-run. A killed build can be resumed in place; a killed training run is restarted from step 0 by
  the next invocation (intermediate checkpoints from the last `--save-every` remain in the log dir).

## 1. Build dataset

```bash
venv/Scripts/python.exe -u training/build_dataset.py "$celeb" \
    --out training/datasets/<slug> --queries "<alias1,alias2>" --count 120 --pages 2 \
    > tmp/build_<slug>.log 2>&1
```

- `--queries` with other spellings of the same person works best: Japanese katakana (yahoojp), Korean
  native name (naver/daum), Russian name (yandex), English aliases. Among the sources only `theplace`
  supports in-site gallery lookup by English name; the others accept localized queries.
- After finishing or interruption, resume with the same command: existing images are skipped, only topping
  up to `--count`. For more use `--pages 4`, or a single-source top-up `--source theplace --pages 5`.
- Check: `ls training/datasets/<slug>/*.jpg | wc -l`, view `training/datasets/<slug>/_review/contact_sheet.jpg`, source list
  `training/datasets/<slug>/_review/sources.csv` (`bing`/`getty` images are watermarked, exclude when selecting).

## 2. Identity consistency check

```bash
venv/Scripts/python.exe training/check_identity.py training/datasets/<slug> --quarantine
```

View `training/datasets/<slug>/_review/identity_check.jpg` (red boxes are suspected non-targets, already moved to
`_review/suspects/`). Threshold defaults to 0.30; if other people or occluded images remain, just don't
pick them in step 3.

## 3. Curate at least 32 images

Use `ReadMediaFile` to view `_review/contact_sheet.jpg`, and look at individual originals when needed.
Selection criteria (quality over quantity):
- Target person, frontal or half-profile (≤45°), clear features, natural/soft light, close-up or medium close-up;
- Varied angles, expressions, hairstyles; prefer natural realistic looks;
- Exclude: sunglasses/heavy occlusion, heavy-makeup studio and heavily filtered magazine shots, watermarks,
  multiple people, blur, duplicates.

Pick **at least 32 images** (24 tested clearly worse than 32/40; default 32). Copy them to `training/datasets/<slug>_32/`,
renumbered `001.jpg` … `032.jpg` (**only jpg in the root**, A1111 training reads the root only; no `.txt`
captions). Also write `sources.csv` (columns: `file,src,orig_file,source_url,asset_id`) and
`contact_sheet.jpg` into `training/datasets/<slug>_32/_review/`.
Keep `--batch-size × --gradient-step = image count` so one optimizer step = one epoch: 24 → `3×8`,
32 → `4×8`, 40 → `5×8` (e.g. 15 → `3×5`, 30 → `3×10`); for any other count use
`--batch-size 1 --gradient-step <N>`.

## 4. Train (validated default recipe)

```bash
venv/Scripts/python.exe -u training/train_embedding.py \
    --name <emb> --data training/datasets/<slug>_32 --vectors 4 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 4 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 25 --image-every 25 --log-dir training/logs/<emb> \
    > tmp/train_<emb>.log 2>&1
```

- Acceleration is on by default (xformers/SDP/channels_last). Measured end-to-end on
  RTX 4070: 150 steps ~7 min, 300 steps ~13 min, 400 steps ~17 min (with the UNet torch.compile that was applied then).
  The log start must contain `training accelerations: xattention=True`
  and `attention optimizer: xformers`, and the end must contain `finished: step=150`, with no
  `Error training embedding`.
- Intermediate checkpoints: `training/logs/<emb>/<YYYY-MM-DD>/<emb>/embeddings/<emb>-{25,50,75,100,125,150}.pt`.
  If the run was killed early, keep the checkpoints already saved and sample them before deciding to retrain.
- When to deviate from the default recipe: only under budget/VRAM limits or at user request; with larger sets
  (40+) use `--vectors 8`, `--steps 180–250`; short recipes stay without captions. `--lr` also accepts
  staged syntax, e.g. `--lr "0.004:150,0.002:300"` (constant until step 150, then 0.002 until 300).
- Parameter variants measured on the original 24-image set / native base (details in
  `docs/training-guide.md`):

  | Variant | Change from default | Time | Norm | Effect |
  | --- | --- | --- | --- | --- |
  | `v8` | `--vectors 8`, same 150 steps | 7.0 min | 1.37 | stronger identity; weight 1.0 turns heavier on makeup |
  | `d300` | `--steps 300 --lr "0.004:150,0.002:300"` | 13.4 min | 1.40 | smoother, more settled face |
  | `v10d400` | `--vectors 10 --steps 400 --lr "0.004:150,0.002:300,0.001:400"` | 17.3 min | 1.67 | strongest features, heaviest run |
  | `lr005` | `--lr 0.005`, same 150 steps | 6.8 min | 1.73 | stronger identity, slightly more mature look |

  Train variants only when the user asks to compare versions; otherwise train the default once.

## 5. Validation and checkpoint selection

1. Metrics: `step=150`, shape `(4, 768)`, base model name, per-vector norm
   `v.float().norm()/sqrt(v.shape[0])` ~1–3 for short recipes:

```bash
venv/Scripts/python.exe -c "import math, torch; d=torch.load('models/embeddings/<emb>.pt', map_location='cpu', weights_only=False); v=next(iter(d['string_to_param'].values())); print(d['step'], tuple(v.shape), d['sd_checkpoint_name'], round(float(v.float().norm())/math.sqrt(v.shape[0]), 2))"
```

2. Sample: fixed seeds (e.g. 1234 and 42), on at least 2 realistic base models, check whether the face looks
   realistic and like the person. Single-checkpoint example:

```bash
venv/Scripts/python.exe -u training/train_embedding.py \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --sample "a close-up photo of (<emb>:0.7), a woman, natural light, 35mm photo" \
    --sample-count 2 --sample-seed 1234 --sample-out tmp/ti_samples/<emb>_base
```

Run again on another base model (e.g. `E:/SDDownloads/darkphoenixRealisticV10.safetensors` if present).
Change `woman/man` in the prompt to match the person; start weights at 0.5–0.8. When comparing several
embeddings/variants, keep prompt, base model and seeds identical and sample a weight grid (0.6 / 0.8 / 1.0),
then tile the images into one labelled contact sheet for `ReadMediaFile`; judge per-seed consistency rather
than one lucky image.

3. Compare intermediate `.pt` files one by one: copy candidates to distinct names (e.g.
   `models/embeddings/<emb>_c125.pt`), swap the name in the prompt and sample, inspect with `ReadMediaFile`,
   pick the step that looks most like the person and most natural, then copy it over to
   `models/embeddings/<emb>.pt`. Judge by generated images, not by norm or trainer previews.
4. If all look stylized/plastic: lower weight to 0.5–0.6 first; if still bad, go back and re-pick images
   (data matters more than steps), or retrain suspect steps; don't blindly add steps.
5. Report to the user: candidate/curated counts, curated set path, `step/shape/base/norm`, validation sample
   paths, recommended weight (0.5–0.8), and note that in the WebUI Settings the CLIP stop at last layers
   should be set to 1.

## Quick FAQ

- Build gets 0/too few images: add `--queries`, add `--pages`, or `--source theplace` (English name)/
  `naver` (Korean).
- Training exits with code 2 saying WebUI is running: ask the user to close the UI on 7860/7861 and rerun,
  or with ≥2 GB free VRAM add `--allow-running-ui` (notably slower).
- Training was killed or interrupted: rerun the same command (it rebuilds `<emb>.pt` from step 0), or sample
  the latest saved `<emb>-<step>.pt` checkpoint first and only retrain if none is usable.
- Output `models/embeddings/<emb>.pt` already exists: use another `--name` (e.g. `<emb>_v2`), or ask the user
  before overwriting.
- Reference finished artifact: `models/embeddings/krystal_jung_v15.pt` (24 images from `training/datasets/krystal_jung_mv4`,
  native base, 4 vectors, 150 steps, passed validation).
