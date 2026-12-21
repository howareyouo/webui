# Embedding training guide (Textual Inversion)

This document locks in the experience below so that the next time we train an embedding for anyone,
the first run produces a usable file:

- **Default recipe (image count raised to 32 on 2026-12-21)**: at least 32 curated images, 4 vectors,
  150 steps, lr 0.004, base model is the already-downloaded native
  `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors`. The 24-image version of this recipe was
  validated 2026-12-20 (`krystal_jung_v15`): natural realistic faces on 4 base models and 3 seeds, better
  than `krystal_jung_mv4` trained on darkphoenix (clearly stylized under the same parameters). A later
  side-by-side test (2026-12-21) showed 24 images clearly worse than 32/40, so the default minimum is now
  32 (32 images → `--batch-size 4 --gradient-step 8`). New people use native base + this style by default.
  **Identity caveat (measured 2026-12-21, on the original 24-image set)**: an ArcFace check on the five
  variants showed `v15` has the weakest likeness to the source set (mean 0.147 cosine to the dataset
  centroid vs 0.389 for `v10d400`); the same 24/4/150 recipe with `--lr 0.005` (`krystal_jung_lr005`) is
  the better default at the same ~7 min cost, and `v10d400` is the strongest-likeness option (details in
  "Parameter variants").
- **Training acceleration (measured 2026-12-20, on by default)**: xformers + SDP + channels_last,
  ~3.4 s/step (baseline 11.4 s/step, 150 steps ~7–8 min end-to-end); before training it detects
  7860/7861 and asks you to close a running UI first (waits up to 120 seconds).
- The pitfalls from training `krystal_jung` on 2026-12-19 and the single-vector baseline workflow (292
  images, 2400 steps, 16 min); only used when the dataset is very large or when reusing the old flow.
- The item-by-item analysis on 2026-12-20 of `models/embeddings/celebrity/` (83 `.pt`, 106 `.info`), and
  publicly shared recipes from top-voted JG/SoloTI authors
  ([JG settings as of July 2023](https://imgur.com/a/d348H3k)).
  Recipe families in the archive, reusable commands and the full profile table are in the standalone doc
  [`training-recipes.md`](training-recipes.md).

To reach the quality of the celebrity batch, use "curate at least 32 from a large set + 4 vectors + 150-step short
training + `subject.txt`"; the rest of this doc lists other high-rated routes such as 8 vectors, long
training and LoRA.

## Celebrity batch profile (measured on the local archive)

- Base models: almost all native SD1.5 (`v1-5-pruned-emaonly` 44, `v1-5-pruned` 11, `sd-v1-4` 6),
  clip skip 1, 512×512; plus 3 SD2.1 files with 1024 dims.
- Vector count: of 80 SD1.5 `.pt` files, 79 are multi-vector (mostly 2–10, max 50), only 1 is single-vector.
- Steps: median 3000, range 129–10999; training sets in `.info` descriptions cluster at 12–40 images, and
  emphasize closeups.
- Per-vector norm (total norm / √vectors): p10 / median / p90 = 1.06 / 6.84 / 12.16.
  Top-voted JG short training (4–8 vectors, 119–140 steps, 15 images) has per-vector norm only 1.0–1.4.
- Top-voted samples: `emwats0n` (644 votes, 140 steps, 4 vectors, `v1-5-pruned-emaonly`),
  `koh_amberheard` (589 votes, 8000 steps, 10 vectors), `eliol69` (503 votes, 2999 steps, 12 vectors),
  `emmastone` (369 votes, 7499 steps, 2 vectors).

## Top-voted celebrity embedding reference profiles (local archive)

Filtered from the 83 readable SD1.5 `.pt` files in local `models/embeddings/celebrity/` by votes/downloads;
the parameters (vectors, step, base model, per-vector norm) were measured by actually loading the `.pt`:

| File | Person (series) | Votes / downloads | Vectors | Steps | Base model | Per-vector norm | Dataset / notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `emwats0n` | Emma Watson (JG) | 644 / 15324 | 4 | 140 | v1-5-pruned-emaonly | 1.00 | 15 images, JG settings |
| `j3nna0rt3ga` | Jenna Ortega [JG] | 186 / 2671 | 4 | 135 | v1-5-pruned-emaonly | 1.01 | 15 images; author replaced 6 and retrained, said the old one didn't look like her when smiling |
| `gg4d0t` | Gal Gadot | 175 / 2130 | 4 | 130 | v1-5-pruned-emaonly | 1.06 | 15 images, JG settings |
| `emst0ne` | Emma Stone | 68 / 609 | 8 | 135 | v1-5-pruned-emaonly | 1.05 | 15 images, JG settings; 8-vector short-training sample |
| `emm4St0n3` | Emma Stone | 41 / 433 | 8 | 135 | v1-5-pruned | 1.37 | Another version of the same series |
| `NaomiScott` | Naomi Scott | 68 / 584 | 16 | 150 | v1-5-pruned-emaonly | 1.36 | Short-training high-vector sample |
| `mbe11ucci` | Monica Bellucci (JG) | — / 2274 | 4 | 120 | v1-5-pruned-emaonly | 1.02 | 15 images; author also released a 130-step `mbe11ucci_130` (1.05), said the face looks older → pick among intermediate checkpoints |
| `p3cruz` | Penelope Cruz | 297 / 2739 | 2 | 1000 | v1-5-pruned-emaonly | 2.35 | 18 images, author's "usual settings" |
| `alyd3bc4r` | Alycia Debnam-Carey (JG) | 84 / 850 | 5 | 1000 | v1-5-pruned-emaonly | 3.41 | 18 images, same settings; different vector count → different norm |
| `jenniferc` | Jennifer Connelly | 33 / 359 | 4 | 1675 | v1-5-pruned-emaonly | 3.97 | 24 images, GA 6 (closest image count to local mv4) |
| `koh_pokimane` | Pokimane | 361 / 4581 | 10 | 2749 | sd-v1-5-pruned-emaonly | 6.30 | `koh_` long-training series |
| `eliol69` | Elizabeth Olsen | 503 / 4759 | 12 | 2999 | v1-5-pruned | 5.80 | High-vote long training |
| `emiliaCl1` etc. | Emilia Clarke / Emily Blunt / Jessica Alba / Emma Stone / Naomi Scott | 35–84 / 413–891 | 6–10 | 4000 | v1-5-pruned-emaonly | 6.67–7.20 | 4000-step series (`emiliaCl1`, `emilyB3`, `jessicaAlb`, `emmaSto1`, `naomiSco1`, `elizaD1`, `evagr33n`), norms clustered around 7 |
| `m3w1nst34d` | Mary Elizabeth Winstead | 129 / 1306 | 2 | 4200 | sd-v1-5-pruned | 6.13 | 18 images, 2-vector long training |
| `evagreen` | Eva Green | 28 / 353 | 2 | 4179 | v1-5-pruned-emaonly | 7.74 | 40 images, lr 0.005, batch 1 / GA 1 |
| `abrie_subject` | Alison Brie | 70 / 1146 | 3 | 4476 | v1-5-pruned-emaonly | 6.81 | High-quality face closeups, flipped and cropped before training |
| `scarjo_subject` | Scarlett Johansson | 38 / 607 | 3 | 5433 | v2-1_512-nonema | 6.28 | SD2.1 (1024 dims); staged lr + grad clip norm 0.1, 14 images |
| `AnyaT_SoloTI` | Anya Taylor-Joy | 72 / 771 | 38 | 6000 | v1-5-pruned-emaonly | 8.72 | SoloTI large-vector series (same series `EvaG_SoloTI` 19 vectors / 200 steps, `SaoirseR_SoloTI` 38 vectors / 200 steps) |
| `emmastone` | Emma Stone | 369 / 4291 | 2 | 7499 | sd-v1-4 | 7.07 | High-vote old long training, 2 vectors |
| `koh_amberheard` | Amber Heard | 589 / 6308 | 10 | 8000 | sd-v1-5-pruned-emaonly | 11.22 | Local top-voted long training, norm 11.2 |
| `macfoyv12` | Mackenzie Foy | 220 / 2355 | 7 | 10999 | v1-5-pruned | 9.40 | 10999 steps, author labels v1.2 |

Notes: `mbe11ucci` has no vote stats in `.info` (2274 downloads); the "140-step" in `emwats0n`'s description
matches archive `step=140`, while `gg4d0t`/`j3nna0rt3ga` descriptions say 130/135 and archives say
`step=129/134`; the 1-step difference is A1111's step counting convention and doesn't affect reproduction.

Reusable conclusions from these top-voted profiles:

- **Short-training group (≤300 steps, 20 items)**: JG-style 130–150 steps, 4–8 vectors, 15 images, native
  SD1.5, per-vector norm 1.0–1.4 (`NaomiScott` 16 vectors 1.36; exception `Dana Scully` 250 steps 5.04).
  Local `krystal_jung_mv4` (150 steps, 4 vectors, norm 1.24) falls exactly in this range.
- **Medium/long-training group (>300 steps, 63 items)**: 1000–11000 steps, mostly 2–12 vectors (plus
  26/38-vector SoloTI), per-vector norm mostly 2.4–11.2; the 4000-step, 10-vector batch stabilizes at
  6.7–7.2, usable as the target range when "stronger identity binding" is wanted.
- **Common base model**: top-voted files are almost all native SD1.5 (`v1-5-pruned-emaonly` / `v1-5-pruned` /
  `sd-v1-4`). The official `v1-5-pruned-emaonly.safetensors` is already downloaded to
  `models/Stable-diffusion/` (4,265,146,304 bytes, SHA-256
  `6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa`), usable directly as `--ckpt`.
- **Data matters more than steps**: `j3nna0rt3ga` only became satisfactory after replacing 6 unideal images
  and retraining; `abrie_subject` explicitly used high-quality face closeups flipped+cropped; `jenniferc`
  reached norm 3.97 with 24 images + GA 6.
- **More steps isn't better**: the same author trained Monica Bellucci from 120 to 130 steps and said the
  130-step version looks older — short training must keep intermediate checkpoints (locally saved every
  15–25 steps) and compare each one.

## Default recipe: celebrity-style multi-vector short training (validated as v15 on 24 images; default now ≥32; use `--lr 0.005` per identity check)

### Measured 2026-12-20: `krystal_jung_mv4` (darkphoenix version, kept as alternative)

From `training/datasets/krystal_jung/` (292 images), pre-filtered by sharpness/face ratio/dedupe and manually re-picked,
took 24 natural-light face photos (no `.txt` labels, only jpg in root, source list and contact sheet in
dataset `_review/`), command:

```bash
venv/Scripts/python.exe -u training/train_embedding.py \
    --name krystal_jung_mv4 --data training/datasets/krystal_jung_mv4 --vectors 4 \
    --ckpt E:/SDDownloads/darkphoenixRealisticV10.safetensors \
    --batch-size 3 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 25 --image-every 25 --log-dir training/logs/krystal_jung_mv4
```

| Item | Value |
| --- | --- |
| Dataset | 24 images (multiple of 3), no captions, `subject.txt` |
| Vectors / steps / lr | 4 vectors / 150 steps / `0.004` constant |
| batch / gradient-step | 3 / 8 (`N // 3`; 15 images → 5, 30 images → 10, 1 step = 1 epoch) |
| Base model / clip skip | darkphoenixRealisticV10 / 1 |
| Latent sampling / saving | `deterministic` / saves `.pt` and preview every 25 steps |
| Duration | 47.8 min (~19 s/it; acceleration was off then and shared the RTX 4070 with the user's Gradio UI; with current default acceleration the same config takes ~8–10 min) |
| Artifact | `models/embeddings/krystal_jung_mv4.pt`: step 150, shape `(4, 768)`, per-vector norm 1.24 |
| Validation | User feedback: better than the `krystal_jung` single-vector baseline |
| Usage tip | Start prompt weight at `0.5–0.8`; 1.0 easily looks over-retouched/heavy makeup |

### Measured 2026-12-20: `krystal_jung_v15` (native base version; superseded by `lr005` on identity, see Parameter variants)

Same dataset (24 images from `training/datasets/krystal_jung_mv4`) and exactly the same parameters as mv4, only `--ckpt`
switched to the official `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors`:

```bash
venv/Scripts/python.exe -u training/train_embedding.py \
    --name krystal_jung_v15 --data training/datasets/krystal_jung_mv4 --vectors 4 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 3 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 25 --image-every 25 --log-dir training/logs/krystal_jung_v15
```

| Item | Value |
| --- | --- |
| Dataset / params | Same as mv4 (24 images, 4 vectors, 150 steps, lr 0.004, batch 3 / grad-step 8, `subject.txt`) |
| Base model / clip skip | `v1-5-pruned-emaonly.safetensors` (sha256 `6ce0161689…`) / 1 |
| Duration | 77.5 min (~18.7–30.6 s/it; acceleration was off then and shared the RTX 4070 with the UI, reasons in the "Training acceleration" section; with current default acceleration the same config takes ~7–8 min end-to-end) |
| Artifact | `models/embeddings/krystal_jung_v15.pt`: step 150, shape `(4, 768)`, per-vector norm **1.37** |
| Intermediate checkpoints | `training/logs/krystal_jung_v15/2026-12-20/krystal_jung_v15/embeddings/krystal_jung_v15-{25,50,75,100,125,150}.pt` + same-named previews |
| Comparison validation | Seeds 1234 / 42 / 202, weight 0.7, prompt `a close-up photo of (<name>:0.7), a korean woman, natural light, 35mm photo`, 28 steps Euler a; on four base models vanilla, darkphoenix, anotherRealisticMix3, qchanRealisticMix_v40, v15 is natural realistic in all cases; mv4 under the same conditions is clearly stylized/plastic in all cases and even shows an elderly face on vanilla |
| Comparison sheets | `tmp/ti_samples/v15cmp_sheet.jpg` (4 base models × seed 1234), `tmp/ti_samples/v15cmp2_sheet.jpg` (vanilla/darkphoenix × seeds 42/202); originals in `tmp/ti_samples/v15cmp/`, `tmp/ti_samples/v15cmp2/` |

Lessons:

- Native base isn't just "for sharing": with the same data/steps/lr, v15 trained on it is clearly more
  natural than mv4 on darkphoenix, showing top-voted JG-style authors insist on `v1-5-pruned-emaonly` for a
  real reason.
- Use native base by default for new people from now on; still compare intermediate `.pt` files one by one
  (v15 norm 1.37 vs mv4 1.24 both fall in the 1.0–1.4 range; norm alone can't distinguish quality, you must
  look at generated images).
- Output filenames distinguish base models; to replace the `mv4` in use in the UI, refresh the
  Extensions/Embedding panel and select `krystal_jung_v15`, or tell me to rename and overwrite.

Lessons:

- `--vectors 4` is the parameter with the biggest gain over the single-vector baseline, output `(4, 768)`
  (the celebrity archive also has 8-vector versions).
- First round keeps the caption-less `subject.txt`: ≥32 curated jpgs by default (24 measured worse), no need to write `.txt`
  first.
- Save intermediate `.pt` every 15–25 steps, pick the step that looks most like the person and copy it over
  `models/embeddings/<name>.pt`; short recipes cap at 140–200 steps, don't copy the 2400-step single-vector
  baseline directly.
- The 15-image captions variant (`subject_filewords.txt` + shuffle tags + tag drop 0.1) was tried as
  `krystal_jung_mv4b`, stopped at 80/150 steps, never validated, not recommended; new people start with the
  caption-less default recipe.
- `PersonalizedBase` clamps `gradient_step` to `min(gradient_step, N // batch_size)`, so with
  `batch × gradient-step = N` (e.g. 24 → `3×8`, 32 → `4×8`, 40 → `5×8`) each optimizer step is exactly 1
  epoch (with 15 images even setting 15 only takes effect as 5; 30 images → 10). When N isn't a multiple of
  the chosen batch size use `--batch-size 1 --gradient-step N`.

### Parameter variants (measured 2026-12-20 on `krystal_jung`)

Four extra versions were trained on the same 24 images / native `v1-5-pruned-emaonly` / clip skip 1 /
`subject.txt` / deterministic / batch 3 + gradient-step 8, changing only the flags shown. All finished with
exit 0; each keeps 25-step checkpoints under `training/logs/<name>/2026-12-20/<name>/embeddings/`.

| Version | Changed flags | Time | Shape / norm | Observed effect (same prompt, vanilla base, seeds 1234 + 42, weights 0.6 / 0.8 / 1.0) |
| --- | --- | --- | --- | --- |
| `krystal_jung_v8` | `--vectors 8 --steps 150` | 7.0 min | `(8, 768)` / 1.37 | Stronger likeness/features; at weight 1.0 lips and eyes become heavier (more artificial), 0.6–0.8 is the usable range |
| `krystal_jung_d300` | `--steps 300 --lr "0.004:150,0.002:300"` | 13.4 min | `(4, 768)` / 1.40 | Smooth, airbrushed/idol-like look, very stable across weights; least variation/character |
| `krystal_jung_v10d400` | `--vectors 10 --steps 400 --lr "0.004:150,0.002:300,0.001:400"` | 17.3 min | `(10, 768)` / 1.67 | Most defined adult features and hair; at 1.0 face gets longer/older; prefers 0.6–0.8 |
| `krystal_jung_lr005` | `--lr 0.005` (same 150 steps) | 6.8 min | `(4, 768)` / 1.73 | Close to v15 but sharper, slightly more mature; higher norm does not hurt naturalness here |

- Comparison sheets (5 versions × 3 weights × 2 seeds, 512×512, 28 steps Euler a):
  `tmp/ti_samples/variants/variants_sheet_s1234.jpg` and `variants_sheet_s42.jpg`; single images in
  `tmp/ti_samples/variants/`.
- **Identity measurement (2026-12-21, ArcFace `buffalo_s`, cosine to the 24-image source centroid;
  source images sit at 0.687, same-identity generated faces typically ≥ 0.40)**: the visual ranking
  and the identity ranking disagree. `v15` looked natural but is the weakest likeness; `v10d400`
  at weight 0.8–1.0 is the only variant that repeatedly crosses the same-identity range.

| Version | Mean (all weights/seeds) | w0.6 | w0.8 | w1.0 | Self-consistency |
| --- | --- | --- | --- | --- | --- |
| `krystal_jung_v15` | 0.147 | 0.057 | 0.096 | 0.288 | 0.790 |
| `krystal_jung_d300` | 0.225 | 0.143 | 0.215 | 0.317 | 0.829 |
| `krystal_jung_v8` | 0.277 | 0.218 | 0.228 | 0.385 | 0.792 |
| `krystal_jung_lr005` | 0.335 | 0.203 | 0.359 | 0.443 | 0.846 |
| `krystal_jung_v10d400` | 0.389 | 0.214 | 0.450 | 0.501 | 0.790 |

- Recommendation: `lr005` is the default replacement for `v15` (same 24/4/150 recipe with `--lr 0.005`,
  6.8 min, most self-consistent); `v10d400` at weight 0.8 gives the strongest likeness with natural
  results (weight 1.0 over-ages); `d300` is smooth/stable but weak likeness; `v8` needs weight 1.0 to
  become recognizable and then looks heavier; `v15` is natural but too generic.
- Multi-vector versions (`v8`, `v10d400`) respond more strongly to prompt weight: compare at 0.6–0.8 first;
  weight 1.0 is usually over-makeup/over-aged.
- Evaluation pitfall: judging only by "which looks most natural" favors under-trained embeddings; run the
  ArcFace-to-source-centroid check (`insightface` `buffalo_s` is already installed; pad generated images
  with `cv2.copyMakeBorder(..., BORDER_REFLECT)` before detection, close-up faces fail detection without it)
  before ranking variants.
- For a multi-version comparison, generate one fixed-seed grid in a single booted process (`--sample` per
  prompt is fine too), then tile images with labels and inspect via `ReadMediaFile`; avoid comparing single
  lucky images.
- If a training run is killed mid-way (e.g. background task timeout without `disable_timeout`), rerunning
  the same command restarts from step 0 and overwrites `models/embeddings/<name>.pt`; checkpoints already
  saved every 25 steps in the log dir remain available for sampling.

### General workflow (default path for a new person)

```bash
# 1. Build dataset: first grab 60–100 candidates (reuse an existing large set if available)
venv/Scripts/python.exe training/build_dataset.py "Person Name" \
    --out training/datasets/person --queries "..." --count 80

# 2. Identity quarantine + manual curation: keep at least 32 of the sharpest, multi-angle natural-light
#    frontal/half-profile closeups in root, move the rest to a subdir (A1111 training reads root only);
#    keep batch × gradient-step = image count (32 → batch 4 × gradient-step 8)
venv/Scripts/python.exe training/check_identity.py training/datasets/person --quarantine

# 3. Train (32 images example: batch 4 × gradient-step 8 = 32; keep batch × gradient-step = image count,
#    e.g. 24 → batch 3, 40 → batch 5)
#    Use native v1-5-pruned-emaonly (measured more natural than darkphoenix); other realistic models work too
#    Close the WebUI first: the script detects 7860/7861 and waits up to 120 s, then aborts
#    Acceleration (xattention) is on by default, no extra flags needed
venv/Scripts/python.exe training/train_embedding.py \
    --name person_name --data training/datasets/person --vectors 4 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 4 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 25 --image-every 25 --log-dir training/logs/person_jg

# 4. Sample validation (see the validation checklist below)
venv/Scripts/python.exe training/train_embedding.py \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --sample "a close-up photo of (person_name:0.7), a woman, natural light, 35mm photo" \
    --sample-count 2 --sample-out tmp/ti_samples/check
```

### JG-style public settings (recipe source)

lr `0.004`, gradient clipping `disabled`, batch size `3`, gradient accumulation steps = number of dataset
images, 512×512, max steps `140–160`; template uses `custom_subject_filewords.txt` with `[filewords]`
(corresponding to `subject_filewords.txt` in this repo), with shuffle tags on, tag drop out `0.1`, latent
sampling `deterministic`, saving `.pt` and previews every 10 steps. Output shape `(4, 768)` (some `(8, 768)`),
most authors use 15 curated closeups. The locally validated `krystal_jung_mv4` works equally well with
`subject.txt` and no captions; `.txt` tags + `--shuffle-tags --tag-drop-out 0.1` is an optional enhancement,
use it only when every image has a non-identity description.

## Other high-rated training methods / parameters (in recommended order to try)

1. **Native `v1-5-pruned-emaonly` base (official base in place)**: most top-voted celebrity files (e.g.
   `emwats0n`) are trained on official SD1.5 base and generalize best across base models. Already downloaded
   locally to `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors` (SHA-256 above); just swap
   `--ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors` in the same command to compare.
   Measured: its CLIP text encoder vs `darkphoenixRealisticV10` has cosine 1.00000 and relative L2 difference
   0.25%, so locally the gap is tiny; use it to retrain when the file is to be shared or used across unknown
   model versions.
2. **8 vectors / 30–40 images**: in the celebrity archive 80 SD1.5 `.pt` files are mostly 2–10 vectors (max 50),
   and there are `(8, 768)` outputs. With more images use `--vectors 8`, `batch × gradient-step = image count`
   (e.g. 40 → `--batch-size 5 --gradient-step 8`), 180–250 steps; or constant then decay: `--lr "0.004:150, 0.001:100"`.
   Measured `krystal_jung_v8` (24 images, 8 vectors, 150 steps) finished in 7.0 min at norm 1.37 with
   stronger likeness; see "Parameter variants" above.
3. **Classic long-training recipe (high votes, but takes several times longer than short training)**: 2–10
   vectors, 15–40 images, 1000–8000 steps, `lr 0.002–0.005`. Top-voted celebrity samples: `koh_amberheard`
   (589 votes, 8000 steps, 10 vectors), `eliol69` (503 votes, 2999 steps, 12 vectors), `emmastone` (369 votes,
   7499 steps, 2 vectors), `evagreen` (4180 steps @ 0.005, 40 images). Or `scarjo_subject` public settings:
   14 images, 3 vectors, batch 1, GA 4, gradient clip norm 0.1, staged lr:

```bash
venv/Scripts/python.exe training/train_embedding.py \
    --name person_name --data training/datasets/person --vectors 3 \
    --ckpt E:/SDDownloads/darkphoenixRealisticV10.safetensors \
    --batch-size 1 --gradient-step 4 \
    --lr "0.05:10, 0.001:35, 0.005:1000, 0.001:2500, 0.0005:5000, 0.0001" \
    --clip-grad-mode norm --clip-grad-value 0.1 \
    --steps 5000 --save-every 500 --image-every 0 \
    --log-dir training/logs/person_long
```

Long training reaches per-vector norm 5–12; use it when the short recipe isn't good enough.

4. **Per-image captions (for style locking/overfitting)**: give each image a same-named `.txt` containing only
   non-identity attributes (hairstyle, clothing, scene, lighting, angle; no person name), and use
   `--template subject_filewords.txt --shuffle-tags --tag-drop-out 0.1` to replicate the JG template.
   This time get the caption-less default recipe working first; add captions for comparison when there's a
   clear sign of style binding.
5. **LoRA / other networks (higher identity ceiling, but no longer an embedding)**: Textual Inversion only
   trains the CLIP text side, so identity detail has a ceiling; doing LoRA on the same data (rank 8–32, about
   1000–2000 steps, lr 1e-4) usually looks more like the person, at the cost of base-model-specific loading
   and larger files. For embedding use cases try routes 1–4 above first.
6. **Data-side gains usually beat tuning**: pre-filter a large set by sharpness/face ratio/similarity, then
   manually re-pick, excluding heavy filters, heavy-makeup studio shots, occlusion and duplicates; keep
   natural light, multiple angles, different expressions; ≥32 images is the default training-set size (24 measured clearly worse than 32/40).

## Baseline workflow: krystal_jung (292 images, single vector, 2400 steps)

```bash
# 1. Build dataset (skip if it exists; resume tops up)
venv/Scripts/python.exe training/build_dataset.py "krystal jung" \
    --out training/datasets/krystal_jung --queries "크리스탈 정,정수정" --count 300

# 2. Identity quarantine (A1111 reads only the dataset root, _review/ subdir is ignored)
venv/Scripts/python.exe training/check_identity.py training/datasets/krystal_jung --quarantine

# 3. Train (background, ~3 it/s)
venv/Scripts/python.exe training/train_embedding.py \
    --name krystal_jung --data training/datasets/krystal_jung \
    --ckpt E:/SDDownloads/darkphoenixRealisticV10.safetensors \
    --steps 2400 --lr 0.002 --image-every 400 --save-every 400 \
    --log-dir training/logs/run4 > tmp/train_ti.log 2>&1

# 4. Sample validation (another process, ~20 s)
venv/Scripts/python.exe training/train_embedding.py \
    --ckpt E:/SDDownloads/darkphoenixRealisticV10.safetensors \
    --sample "a close-up photo of (krystal_jung:0.5), a korean woman, natural skin texture, natural light, 35mm photo" \
    --sample-count 2 --sample-out tmp/ti_samples/check
```

### krystal_jung baseline parameters (verified working)

| Parameter | Value | Notes |
| --- | --- | --- |
| clip_skip | 1 (script default) | Must match the celebrity batch; training with skip=2 crashes |
| vectors | 1 | 292 images with single vector; use 4–8 for celebrity style |
| steps | 2400 (292 images ≈ 8 epochs) | 6000 steps overfits |
| lr | 0.002 | 0.005 steps too big, vector norm 4.41 already distorts |
| batch / gradient_step | 1 / 1 | Matches UI default |
| Resolution | 512×512, varsize off | Dataset is already cropped to 512 squares |
| template | `subject.txt` | No `.txt` captions in dataset, filename is the placeholder |
| latent_sampling | `once` | Pre-encoding 290 images takes ~1 min, after that each step is just forward+backward |
| save / image every | 400 / 400 | Saves intermediate `.pt` and one preview every 400 steps |
| clip_grad | disabled | Matches UI default |

Duration reference (RTX 4070, **sharing the GPU with webui in the browser**): ~2.9–3.0 it/s, 2400 steps =
16 min. Exclusive GPU ~3.5–4 it/s. Each preview image takes ~3 s (20 steps Euler a).

## Most important: CLIP skip must align with the space of the base vector

- `config.json`'s `CLIP_stop_at_last_layers` is currently **2**, while the celebrity `.pt` batch
  (`sd_checkpoint_name` is `v1-5-pruned*`) was trained under **clip skip=1**. Training with skip=2, the
  vector norm only grows to ~2.4, and sampling/preview collapses into garbled color blocks.
- `training/train_embedding.py` now has `--clip-skip`, **default 1**, overriding
  `shared.opts.CLIP_stop_at_last_layers` after `initialize()`, independent of `config.json`. Applies to both
  training and `--sample`.
- To use it in the user's UI (skip=2), embeddings trained with skip=1 are a bit weaker in the UI; training
  with `--clip-skip 2` to make the UI work means the norm won't grow and is unstable. **Uniformly use
  skip=1**, or change CLIP stop at last layers to 1 in UI Settings. `--sample` producing a normal face only
  proves the sampling-side skip matches training.
- To decide whether "training crashed": first confirm both sides use the same skip, then load the `.pt` and
  look at the **per-vector norm** (`vec.norm() / sqrt(vec.shape[0])`). Long training is often 4–12, but
  top-voted celebrity JG short training is only 1.0–1.4, low norm isn't failure; final judgement is
  `--sample` output.

## Base model must be realistic SD1.5

- The repo `config.json` default `asian/dksAnimeMergeV10` is an anime merge model (merges include
  `animerge_v25`). Training a real-person TI on it can't learn the identity, previews are garbled/pixelated
  faces. **Switch to a realistic base with `--ckpt` before training.**
- The 2.1–2.5 GB files in `E:\SDDownloads` were individually checked via safetensors header, all SD1.5, usable
  for TI directly: `darkphoenixRealisticV10` (final pick for krystal), `anotherRealisticMix3`,
  `qchanRealisticMix_v40`, `dogemix_v20`, `dreamPhotoFluxAll`, `bravoForesight_mk2`.
- The celebrity batch was trained on native `v1-5-pruned-emaonly` / `v1-5-pruned`, which is why it transfers
  across realistic models. The official `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors` is downloaded
  locally (4.0 GiB fp32, SHA-256 `6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa`,
  1145 safetensors header keys), **now the default training base**.
- Native base vs local realistic models' CLIP text encoder measured nearly identical: against
  `darkphoenixRealisticV10`, `anotherRealisticMix3`, `qchanRealisticMix_v40` cosine all 1.00000, relative L2
  difference only 0.24%–0.29%; local realistic models pairwise cosine also ≈1.0000 (relative L2 0.2%–1.0%).
  **But training results can differ a lot**: same data and parameters, vanilla-trained `krystal_jung_v15` is
  natural realistic on 4 base models and 3 seeds, darkphoenix-trained `krystal_jung_mv4` is stylized/plastic
  under the same conditions (see the v15 comparison validation above). So use native base uniformly for new
  people; don't switch to merge models just because the text encoders look close.
- Earlier `krystal_jung` (single vector) and `krystal_jung_mv4` (4 vectors) trained on
  `darkphoenixRealisticV10` are both kept; mv4 is still usable in the UI, but prefer `krystal_jung_v15` for new
  training.
- Just pass `--ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors`, no other changes needed.
- The same `--sample` prompt + seed, swapping base models, gives horizontal comparisons; check the baseline
  before starting training.
- During validation, put the same embedding on two base models for one image each, to avoid misjudging "it's
  just the wrong base model".

## Training acceleration and UI occupancy check (on by default)

`training/train_embedding.py` turns on all training acceleration by default; training commands are exactly the
same as above, no extra flags.

### 2026-12-20 benchmark

Conditions: RTX 4070 12 GB idle (UI not holding a model), `training/datasets/krystal_jung_mv4` 24 images, 4 vectors,
batch 3, gradient-step 8, lr 0.004, native `v1-5-pruned-emaonly`.

| Config | Measured | 150-step estimate |
| --- | --- | --- |
| Baseline: no attention optimization (`training_xattention_optimizations=False` → `undo_optimizations()`, and no `--xformers`) | 4 steps 45.7 s, **11.42 s/step** | ~29 min |
| `--xformers --opt-sdp-attention --opt-channelslast` + `training_xattention_optimizations=True` | 4 steps 13.7 s, **3.42 s/step** (~3.3×) | ~8–9 min |
| During the 2026-12-20 runs, UNet torch.compile was applied on top (since removed): ~**2 s/step**, VRAM ~6.5 GB | ~8–9 min total |

End-to-end durations measured with default acceleration on 2026-12-20 (UI closed, 24 images, batch 3,
gradient-step 8, native base): 150 steps **6.8–7.0 min** (`v8`, `lr005`), 300 steps **13.4 min** (`d300`),
400 steps **17.3 min** (`v10d400`); ~2.3 s/step during training in all runs.

- Why mv4 (47.8 min) / v15 (77.5 min) were slow before:
  - `shared.opts.training_xattention_optimizations` defaults to False, so `textual_inversion.train()` calls `undo_optimizations()`;
  - the standalone script wasn't passing `--xformers`, and `modules/import_hook.py` sets `sys.modules["xformers"]` to None;
  - shared GPU with the running WebUI (VRAM 11.6/12.3 GiB, utilization 100% at the time).
  All three are now handled: the script passes `--xformers --opt-sdp-attention --opt-channelslast`
  by default and forces `training_xattention_optimizations=True` after `initialize()`.
- The startup log prints `training accelerations: xattention=True` and
  `attention optimizer: xformers`; those two lines mean acceleration is active.
- For compatibility troubleshooting can be turned off: `--no-xattention` (attention optimizations).

### Close WebUI before training (default check)

Before loading the model the script checks whether 127.0.0.1:7860 / 127.0.0.1:7861 have a WebUI listening:

- UI detected: prints WARNING, waits up to `--ui-wait` seconds (default 120) for the user to close it;
  on timeout doesn't start training, exit code 2.
- `--allow-running-ui`: ignore the check and keep training (shares GPU with UI, notably slower).
- `--ui-wait 0`: exit immediately when UI is detected, no waiting.
- `--sample` mode doesn't check (only renders images, doesn't hold the GPU long).

## How to use this embedding in prompts

- Single vector (krystal baseline): weight **0.5–0.7** is most natural: `(krystal_jung:0.5)` gives realistic
  photos; `0.7` still natural but features closer; bare `krystal_jung` (weight 1.0) looks mask-like / heavy
  makeup / plastic face, **which doesn't mean training failed**.
- Multi-vector (celebrity style): start at `0.5–0.8`, then compare `1.0`; the weight applies to all vectors,
  easily too strong.
- Every intermediate `.pt` is kept in `<log-dir>/<date>/<name>/embeddings/`; pick the best step, copy it to
  `models/embeddings/<name>.pt` and `--sample`, no retraining needed.

## Pitfalls (all fixed; don't regress when editing code)

1. **torch 2.7 save format**: `torch.save` writes extra `.format_version` and `.storage_alignment` into the
   zip, which `modules/safe.py`'s `allowed_zip_names_re` didn't allow, so **all** embedding loads were
   rejected by the safety check (`Unable to load Textual inversion embedding due to data issue`, then training
   `KeyError`). Both entries were added to the allowlist. A UI started with `--disable-safe-unpickle` doesn't
   go through this check.
2. **Cross-drive checkpoint**: with `--ckpt E:/...`, `modules/util.py`'s `st()` calls
   `os.path.relpath(file, "models")` which raises `ValueError` (Windows can't compute relative paths across
   drives), so model loading fails outright. Added `except ValueError` fallback.
3. **Same-process warm start**: `train_embedding` gets the vector from `embedding_db.word_embeddings[name]`;
   if a same-named `.pt` is already loaded in the process, the new file written by `create_embedding` doesn't
   enter memory and training continues from the old `step`. `training/train_embedding.py` now uses
   `load_textual_inversion_embeddings(force_reload=True)`, so a new process starts from 0. Keep
   `force_reload=True` when editing the script manually.
4. **Preview images don't represent results**: the trainer's built-in 20-step previews are affected by random
   seed, base model, and weight, and are often garbled or collaged. To judge whether a file is usable use only
   `--sample` (28 steps, fixed seed).
5. **Why the UI can't be used**: local 7860 is the user's Gradio UI and **doesn't enable `--api`**, `/sdapi/*`
   all 404. Don't try to train via HTTP API, don't restart the user's UI; use `training/train_embedding.py`
   directly.
6. **GPU contention**: the user's UI permanently holds ~5 GB, training takes ~5–6 GB more; the 4070 12 GB can
   run both but is clearly slower. The script now checks 7860/7861 by default and waits for the UI to close;
   to really share the GPU add `--allow-running-ui` and first check free VRAM with `nvidia-smi` (under 2 GB
   free will OOM).
7. **Files the trainer must not see in the dataset**: `PersonalizedBase` enumerates with `os.listdir(data_root)`,
   subdirectories (`_review/`) are silently skipped as bad images; `sources.csv` is skipped too. So quarantined
   images can stay in the subdir.
8. **Short-recipe steps aren't image passes**: effective GA is clamped to `min(gradient_step, N // batch_size)`;
   with `batch × gradient-step = N` 1 step = 1 epoch. Copying krystal's 2400 steps onto a 15-image set equals
   thousands of epochs, guaranteed overfit (unless that face lookup-table effect is what you want).
9. **Don't regress training acceleration**: `training_xattention_optimizations` defaults to False in A1111, and
   a standalone process not passing `--xformers` is blocked by `import_hook.py`; missing either degrades from
   3.4 s/step to 11.4 s/step. `training/train_embedding.py` now enables and overrides by default; keep the default
   `--xattention` when editing the script.

## Validation checklist

```python
# step / shape / base model / per-vector norm
venv/Scripts/python.exe -c "import math, torch; d=torch.load('models/embeddings/person_name.pt', map_location='cpu', weights_only=False); v=next(iter(d['string_to_param'].values())); print(d['step'], tuple(v.shape), d['sd_checkpoint_name'], round(float(v.float().norm())/math.sqrt(v.shape[0]), 2))"
```

- `step` equals the target steps, shape `(N, 768)` (SD1.5, N is `--vectors`), checkpoint is the base model name.
- Per-vector norm reference: short recipe ~1–3, long training 4–12; don't judge success/failure by norm alone.
- `--sample` output has realistic photo-quality faces and recognizable features; look at one each for fixed
  seed, two base models, multiple weights.
- The training log tail has `finished: step=... elapsed=...` and `result: ...`, no `Error training embedding`.

## Script reference

`training/train_embedding.py` reuses `modules.textual_inversion.train_embedding` and only does a few things:
boot the webui modules (`initialize.imports` → `initialize.check_versions` → `initialize.initialize`, with
`--skip-load-model-at-start`), detect and wait for WebUI to close, set up training acceleration, explicitly
trigger synchronous loading of `shared.sd_model`, call training or sampling.

- `--xattention` / `--no-xattention`: default on, passes `--xformers --opt-sdp-attention --opt-channelslast`
  and forces `training_xattention_optimizations=True`.
- `--allow-running-ui` / `--ui-wait N`: allow training anyway when a WebUI is on 7860/7861 / adjust wait seconds (default 120).

- `--clip-skip`: default 1, overrides `config.json`'s `CLIP_stop_at_last_layers`.
- `--ckpt`: SD1.5 checkpoint at any path, works across drives; if omitted reads the current model from `config.json`.
- `--name` / `--data`: embedding name (writes `models/embeddings/<name>.pt`) and dataset directory.
- `--vectors`: vectors per token (default 1); celebrity-style short training uses 4 (or 8).
- `--batch-size` / `--gradient-step`: effective GA clamped to `min(gradient-step, N // batch-size)`;
  short recipe keeps `batch × gradient-step = N` (e.g. 32 → `batch 4 × gradient-step 8`) so 1 step = 1 epoch.
- `--steps` / `--lr`: `--lr` supports staged syntax `"0.005:100, 0.0005:1000, 0.0001"` (see `learn_schedule.py`).
- `--template`: `subject.txt` or `subject_filewords.txt` (the latter needs same-named `.txt` labels per image).
- `--latent-sampling`: `once` (default, pre-encode once) / `deterministic` (JG recipe).
- `--shuffle-tags` / `--tag-drop-out`: used with `.txt` labels, JG recipe dropout 0.1.
- `--clip-grad-mode` / `--clip-grad-value`: long-training recipe can use `norm 0.1`.
- `--image-every` / `--save-every`: intervals for previews and intermediate `.pt`; `--image-every 0` disables previews.
- `--sample "...":` render only, no training; pair with `--sample-count`, `--sample-seed`, `--sample-out`.
- To stop training midway: Ctrl+C or stop the background task; already saved intermediate `.pt` are unaffected;
  the final file only overwrites `models/embeddings/<name>.pt` on normal completion.
