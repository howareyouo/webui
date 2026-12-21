# Celebrity high-rated embedding training methods (distilled from local archive)

This document independently organizes the training methods of high-rated embeddings in
`models/embeddings/celebrity/`, for direct reuse next time. Data basis:

- Metadata comes from 106 `.info` files in the archive (Civitai snapshots: votes, downloads, description,
  base model, trainedWords).
- Training parameters come from 83 readable `.pt` files (actually `torch.load` the `step` /
  `sd_checkpoint_name` / vector shape) and 20 `.safetensors` (read `emb_params` shape and norm).
- **Per-vector norm** = `vec.norm() / sqrt(vec.shape[0])`, same calibration as `training-guide.md`.
- A few entries only have `.info` or `.bin` (e.g. `ErinMoriarty2`, `AmberHeard1`, `AngourieRice1`), their
  parameters can't be read, so they aren't in the parameter tables.
- Full training workflow, script parameters, base-model/CLIP skip constraints are in `training-guide.md`;
  this is the recipe library.

## Recipe quick reference (ordered by reusability)

| Recipe family | Representative files (votes / downloads) | Scale | Key parameters | Per-vector norm | When to use |
| --- | --- | --- | --- | --- | --- |
| **1. JG short training** | `emwats0n` (644 / 15324) | 15 images, 4 vectors, 130–150 steps | native `v1-5-pruned-emaonly`, lr 0.004, batch 3, GA=1 epoch, `subject_filewords` + shuffle + tag drop 0.1, deterministic | 0.95–1.37 | Default first choice; local `krystal_jung_v15` validated same style (caption-less version) |
| **2. Short training high vectors / fewer steps** | `NaomiScott` (68 / 584), `Anany4P4nd3y` (29 / 389), `*_HM-*` | 3–16 vectors, 129–150 steps | Same JG style; 8–16 vectors, steps stay at 130–150 | 1.07–1.41 | When default 4 vectors isn't close enough, try 8-vector short training first |
| **3. 4000 steps / 10 vectors group** | `emiliaCl1` (84 / 843), `emilyB3` (71 / 804) | ~15–24 images, 10 vectors, 4000 steps | native `v1-5-pruned-emaonly`, stable at norm ≈ 7 | 6.67–7.20 | Need stronger identity binding than short training and don't mind long training |
| **4. Subject refinement group** | `abrie_subject` (70 / 1146), `scarjo_subject` (38 / 607) | 14–20 closeups, 3 vectors, 4476–5433 steps | High-quality face closeups, flip+crop; `scarjo` has full staged lr, clip norm 0.1, batch1/GA4 | 6.28–6.81 | Only targeting a few base models, chasing max similarity |
| **5. Long-training solo recipes** | `koh_amberheard` (589 / 6308), `evagreen` (28 / 353), `emmafuhrmann` (31 / 358) | 15–40 images, 2–12 vectors, 1000–10999 steps | See below where params are public; most don't record lr/batch | 2.35–11.22 | Short training identity not enough, or want flips/more epochs |
| **6. SoloTI large vectors** | `AnyaT_SoloTI` (72 / 771), `EvaG_SoloTI` (26 / 192) | 6–38 vectors, 200–6000 steps | Low norm (short 1.6–1.9), AnyaT 6000 steps norm 8.72 | 1.6–8.72 | Experimental, many vectors, large files, not first choice |
| **7. High-download extreme long training** | `w3day_14` (8337 downloads), `anada` (4178 downloads) | 21 images, 2–10 vectors, 3000–30000 steps | norm 12–28 | 12.16–28.04 | Warning only: high-weight side effects obvious, not recommended to copy |

## 1. JG short training (currently the most worthwhile recipe to copy)

JG-style in the archive (title contains `(JG)` / `[JG]`, or description says "with these settings"):

| File | Person | Votes / downloads | Vectors | Steps | Base model | Norm | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `emwats0n` | Emma Watson (JG) | 644 / 15324 | 4 | 140 | v1-5-pruned-emaonly | 1.00 | 15 images, JG settings |
| `j3nna0rt3ga` | Jenna Ortega [JG] | 186 / 2671 | 4 | 134 | v1-5-pruned-emaonly | 1.01 | 15 images; retrained after replacing 6, said old version didn't look like her when smiling |
| `gg4d0t` | Gal Gadot | 175 / 2130 | 4 | 129 | v1-5-pruned-emaonly | 1.06 | 15 images, JG settings |
| `emst0ne` | Emma Stone | 68 / 609 | 8 | 134 | v1-5-pruned-emaonly | 1.05 | 15 images; 8-vector sample |
| `emm4St0n3` | Emma Stone | 41 / 433 | 8 | 134 | v1-5-pruned | 1.37 | 8-vector sample, switch to pruned base |
| `mbe11ucci` | Monica Bellucci (JG) | — / 2274 | 4 | 119 | v1-5-pruned-emaonly | 1.02 | 15 images; 120-step version |
| `mbe11ucci_130` | Monica Bellucci (JG) | — / 141 | 4 | 129 | v1-5-pruned-emaonly | 1.05 | 130-step version, author says the face looks older → pick among intermediate checkpoints |
| `alyd3bc4r` | Alycia Debnam-Carey (JG) | 84 / 850 | 5 | 1000 | v1-5-pruned-emaonly | 3.41 | 18 images, same "usual settings" scaled up |
| `jenn0rtega` | Jenna Ortega [JG] | 19 / 484 | 4 | 134 | v1-5-pruned-emaonly | 0.95 | Another version of `j3nna0rt3ga` |

Public settings (the author-linked "these settings", local capture in `training-guide.md` "JG-style public settings"):

- `lr 0.004` constant, gradient clipping disabled, batch size 3, effective GA = 1 epoch (15 images → GA 5,
  24 images → GA 8), 512×512, 140–160 steps.
- Template: `subject_filewords.txt` (original `custom_subject_filewords.txt`) + shuffle tags on + tag dropout 0.1.
- `latent sampling = deterministic`, save `.pt` and preview every 10 steps; clip skip 1; base `v1-5-pruned-emaonly`.
- Local reusable command (validated caption-less version, 24 images):

```bash
venv/Scripts/python.exe -u training/train_embedding.py \
    --name person_name --data training/datasets/person --vectors 4 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 3 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 15 --image-every 0 --log-dir training/logs/person_jg
```

When every image has a same-named `.txt` (only non-identity attributes), switch the template to
`--template subject_filewords.txt --shuffle-tags --tag-drop-out 0.1`; for a 15-image dataset change
`--gradient-step` to 5 (A1111 clamps to `min(GA, N // batch_size)`).

Reusable data-side experience:

- `j3nna0rt3ga` only became satisfactory after replacing 6 unideal images and retraining; `mbe11ucci` from
  120 → 130 steps already shows "looks older". Short training must save checkpoints every 10–25 steps and
  compare each one.
- Norm 1.0–1.4 is a normal range, you can't judge quality by norm.

## 2. Short training high vectors / fewer steps

| File | Votes / downloads | Vectors | Steps | Base model | Norm | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `NaomiScott` | 68 / 584 | 16 | 149 | v1-5-pruned-emaonly | 1.36 | High-vector short-training sample |
| `Anany4P4nd3y` | 29 / 389 | 3 | 129 | v1-5-pruned | 1.07 | 129 steps suffices |
| `El1z4b3thOls3n` | 25 / 196 | 8 | metadata title `HM-140` | v1-5-pruned | 1.23 | safetensors; description "trained against Base Models_v1-5-pruned" |
| `Ell4Purn3ll` | 19 / 153 | 8 | title `HM-131` | v1-5-pruned | 1.41 | Same as above |
| `Ev4Gr33n_HM` | 5 / 23 | 8 | title `HM-136` | v1-5-pruned | 1.43 | Same as above |
| `KiernanSh1pka` | 22 / 218 | 12 | title `HM-145` | v1-5-pruned-emaonly | 1.12 | Same as above |

Reusable conclusion: 8 vectors + ~135 steps belongs to the same family as 4 vectors + 150 steps; if 4 vectors
isn't close enough, try `--vectors 8 --steps 150` first instead of stretching directly to 4000 steps.
`NaomiScott`'s 16 vectors 149 steps also works, but more vectors amplify prompt weight more easily; start
generation weights at 0.5–0.7.

## 3. 4000 steps / 10 vectors group

Same group of authors/series style, 4000 steps + 10 vectors, base model all `v1-5-pruned-emaonly`, norms tightly
clustered at 6.7–7.2:

| File | Person | Votes / downloads | Vectors | Steps | Norm |
| --- | --- | --- | --- | --- | --- |
| `emiliaCl1` | Emilia Clarke | 84 / 843 | 10 | 4000 | 7.08 |
| `emilyB3` | Emily Blunt | 71 / 804 | 10 | 4000 | 7.00 |
| `jessicaAlb` | Jessica Alba | 69 / 891 | 10 | 4000 | 6.97 |
| `emmaSto1` | Emma Stone | 37 / 454 | 10 | 4000 | 7.20 |
| `naomiSco1` | Naomi Scott | 36 / 413 | 10 | 4000 | 6.67 |
| `SamaraWeaving1` | Samara Weaving | 30 / 391 | 10 | 4000 | 7.08 |
| `evagr33n` | Eva Green | 52 / 735 | 8 | 4000 | 7.01 |
| `elizaD1` | Eliza Dushku | 35 / 568 | 6 | 4000 | 6.99 |

The archive doesn't record lr / batch / data size for this group (only `.pt` params). Reusable starting point
(lr 0.003 is inferred, watch intermediate checkpoints):

```bash
venv/Scripts/python.exe -u training/train_embedding.py \
    --name person_name_4k --data training/datasets/person --vectors 10 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 3 --gradient-step 8 --steps 4000 --lr 0.003 \
    --template subject_filewords.txt --shuffle-tags --tag-drop-out 0.1 \
    --latent-sampling deterministic \
    --save-every 250 --image-every 0 --log-dir training/logs/person_4k
```

Expected: per-vector norm ≈ 7 at end of training; don't jump prompt weight to 1.0, start at 0.5–0.8.

## 4. Subject refinement group (most complete public details)

| File | Person | Votes / downloads | Vectors / steps | Base model | Norm | Public settings |
| --- | --- | --- | --- | --- | --- | --- |
| `abrie_subject` | Alison Brie | 70 / 1146 | 3×768 / 4476 | v1-5-pruned-emaonly | 6.81 | High-quality face closeups, flipped and cropped before training; author gives average vector strength 0.1996 / magnitude 3.9791 |
| `scarjo_subject` | Scarlett Johansson | 38 / 607 | 3×1024 / 5433 | SD2.1 `v2-1_512-nonema-pruned` | 6.28 | 14 images; lr `0.05:10, 0.001:35, 0.005:1000, 0.001:2500, 0.0005:5000, 0.0001`; Gradient Clip `norm 0.1`; batch 1, GA 4; average strength 0.1579 / magnitude 2.7207 |
| `anada2` | Ana de Armas | — / 870 | 5×1024 / 2999 | SD2.1 768 `v2-1_768-ema` | 8.24 | 20 images; batch size 10, GA 2; lr `0.05:10, 0.02:20, 0.01:60, 0.005:200, 0.002:500, 0.001:3000, 0.0005` |

Reusable points:

- Dataset: only high-quality face closeups, horizontal flip + crop (after doubling the images, `emmafuhrmann`
  also used 15 images + 15 flips).
- Parameters: 3 vectors; batch 1 / GA 4; staged lr; gradient clip norm 0.1; ~5000 steps; checkpoint every 500 steps.
- Local mapped command (applying `scarjo_subject`'s public settings to native SD1.5, **not locally tested**):

```bash
venv/Scripts/python.exe -u training/train_embedding.py \
    --name person_name_subject --data training/datasets/person --vectors 3 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 1 --gradient-step 4 \
    --lr "0.05:10, 0.001:35, 0.005:1000, 0.001:2500, 0.0005:5000, 0.0001" \
    --clip-grad-mode norm --clip-grad-value 0.1 \
    --steps 5000 --template subject.txt --latent-sampling deterministic \
    --save-every 500 --image-every 0 --log-dir training/logs/person_subject
```

- `scarjo_subject` / `anada2` are 1024-dim SD2.1 embeddings and can't be used on SD1.5 base models; the local
  script has only been validated on SD1.5, SD2.1 needs the matching base (`--ckpt` pointing to an SD2.1 model)
  and 1024-dim validation — evaluate separately.
- `abrie_subject`'s "Average vector strength 0.1996" corresponds to the mean of `vec/|vec|`, same calibration
  as `(name:0.2)` weight in prompts, usable directly as a starting weight.

## 5. Long / medium-long training solo recipes

### 5.1 High-vote long training (most don't record lr/batch)

| File | Person | Votes / downloads | Vectors | Steps | Base model | Norm | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `koh_amberheard` | Amber Heard | 589 / 6308 | 10 | 8000 | sd-v1-5-pruned-emaonly | 11.22 | Local top-voted long training, no description |
| `koh_pokimane` | Pokimane | 361 / 4581 | 10 | 2749 | sd-v1-5-pruned-emaonly | 6.30 | `koh_` series |
| `eliol69` | Elizabeth Olsen | 503 / 4759 | 12 | 2999 | v1-5-pruned | 5.80 | High-vote long training, no description |
| `emmastone` | Emma Stone | 369 / 4291 | 2 | 7499 | sd-v1-4 | 7.07 | 2-vector old long training |
| `p3cruz` | Penelope Cruz | 297 / 2739 | 2 | 1000 | v1-5-pruned-emaonly | 2.35 | 18 images, "my usual settings" |
| `macfoyv12` | Mackenzie Foy | 220 / 2355 | 7 | 10999 | v1-5-pruned | 9.40 | 11000 steps, v1.2 |
| `robbie3` | Margot Robbie | 130 / 1533 | 6 | 3001 | v1-5-pruned-emaonly | 7.12 | — |
| `m3w1nst34d` | Mary Elizabeth Winstead | 129 / 1306 | 2 | 4200 | v1-5-pruned | 6.13 | 18 images |
| `beccaf` | Rebecca Ferguson | 75 / 771 | 6 | 3299 | v1-5-pruned-emaonly | 6.89 | — |
| `SamaraWeaving` | Samara Weaving | 70 / 732 | 3 | 4699 | sd-v1-4 | 6.79 | — |
| `sydn3ysw33n3y` | Sydney Sweeney | 69 / 848 | 5 | 3000 | v1-5-pruned | 7.08 | — |
| `Amanda_Seyfried` | Amanda Seyfried | 63 / 747 | 26 | 3001 | v1-5-pruned-emaonly | 6.99 | Large-vector long training |
| `Chz_EllaP` | Ella Purnell | 45 / 509 | 7 | 2000 | v1-5-pruned-emaonly | 10.19 | On the high side for norm |
| `malgillander` | Gillian Anderson | 41 / 824 | 8 | 999 | v1-5-pruned | 6.87 | — |
| `evagreen` | Eva Green | 28 / 353 | 2 | 4179 | v1-5-pruned-emaonly | 7.74 | **40 images, lr 0.005, batch 1, GA 1** |
| `elizadushku` | Eliza Dushku | 24 / 348 | 2 | 1779 | v1-5-pruned-emaonly | 3.93 | **40 images, 1780 steps** |
| `Eiza_Gonzalez` | Eiza Gonzalez | 20 / 217 | 6 | 1999 | v1-5-pruned-emaonly | 6.94 | — |
| `Margot_Robbie_512` | Margot Robbie | 21 / 218 | 8 | 9899 | v1-5-pruned-emaonly | 13.02 | High-norm long training |

### 5.2 Medium/short training with public data size / GA / lr

| File | Votes / downloads | Data size | Vectors / steps | Recorded settings | Norm |
| --- | --- | --- | --- | --- | --- |
| `jenniferc` | 33 / 359 | 24 images | 4 / 1675 | GA 6 | 3.97 |
| `emmafuhrmann` | 31 / 358 | 15 images + 15 flips | 2 / 3419 | 114 epochs (30 images × 114 ≈ 3420 steps → batch 1 / GA 1) | 5.81 |
| `salmah` | — / 159 | more epochs | 4 / 1859 | GA 6 | 4.14 |
| `elizad` | 16 / 201 | 12 images | 4 / 4595 | GA 10; lr `0.004:2400, 0.002…` (description truncated) | 4.57 |
| `nicolekid` | 12 / 112 | 40 images | 5 / 367 | GA 10 | 1.89 |
| `alisonb` | 9 / 113 | 30 images | 5 / 249 | GA 15 | 1.03 |
| `evagreen0` | 1 / 22 | 30 images | 5 / 589 | GA 15, lr 0.004 | 2.51 |
| `p4risa` | — / 204 | realistic + 50% SFW | 6 / 499 | 500 steps | 9.08 |

Reusable conclusions:

- Large GA (6–15) with small image sets (12–40 images) can produce usable low-norm files within 250–1800 steps;
  `jenniferc` (24 images, GA 6, 1675 steps, norm 3.97) sits between short and long training.
- Flipped images are common data augmentation (`emmafuhrmann` 15+15, `abrie_subject` flipped+cropped); the
  local script doesn't auto-flip, so flipped copies must be saved as separate files during dataset prep.
- `s4lm4h4y3kv2` explicitly wrote "Changed the Clip Skip from 2 to 1, added more pictures", consistent with the
  clip skip 1 conclusion in `training-guide.md`.

## 6. SoloTI large-vector group

| File | Format | Person | Votes / downloads | Vectors | Steps | Base model | Norm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `AnyaT_SoloTI` | `.pt` + `.safetensors` | Anya Taylor-Joy | 72 / 771 | 38 | 6000 | v1-5-pruned-emaonly | 8.72 |
| `EvaG_SoloTI` | `.pt` | Eva Green | 26 / 192 | 19 | 200 | v1-5-pruned-emaonly | 1.73 |
| `SaoirseR_SoloTI` | `.pt` | Saoirse Ronan | 9 / 150 | 38 | 200 | v1-5-pruned-emaonly | 1.75 |
| `EmmaS_SoloTI` | `.safetensors` | Emma Stone | 38 / 474 | 38 | — | — | 1.80 |
| `ChloeGM_SoloTI` | `.safetensors` | Chloe Grace Moretz | 59 / 524 | 19 | — | — | 1.73 |
| `ErinM_SoloTI` | `.safetensors` | Erin Moriarty | 67 / 689 | 6 | — | — | 1.86 |
| `DakotaJ_SoloTI` | `.safetensors` | Dakota Johnson | 22 / 309 | 8 | — | — | 1.74 |
| `EllaP_SoloTI` | `.safetensors` | Ella Purnell | 14 / 121 | 13 | — | — | 1.71 |
| `MargaretQ_SoloTI` / `MiriamL_SoloTI` | `.safetensors` | — | 6 / 27, 21 / 200 | 19 | — | — | 1.78 / 1.74 |
| `KatherynW_SoloTI` / `MillaJ_SoloTI` / `NataliaD_SoloTI` | `.safetensors` | — | 40 / 311 etc. | 13 | — | — | 1.60–1.78 |

Reusable point: SoloTI short training (200 steps), even with 19–38 vectors, has norm only 1.6–1.9;
`AnyaT_SoloTI` only reaches 8.72 at 6000 steps. A1111's vector count limit is 75 (`train_nvpt` in
`modules/ui.py`), and this script's `--vectors` can take 38 too; but large vector counts are experimental and
make larger files, not recommended as the default route.

## 7. High-download / extreme long training (warning, not default-recommended)

| File | Downloads | Votes | Vectors | Steps | Base model | Norm | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `w3day_14` | 8337 | — | 10 | 5000 | sd-v1-4 | 23.62 | 21 images, Vector 10, 1.4 |
| `AnaDeArm` | 5966 | — | 2 | 3999 | model | 12.16 | — |
| `anada` | 4178 | — | 4 | 30000 | v1-5-pruned | 23.50 | 30000 steps! |
| `anada_emb` | 3121 | — | 8 | 7249 | sd-v1-5-pruned-emaonly | 7.82 | base version |
| `GITSKrystenR` | 2665 | — | 2 | 1000 | sd-v1-4 | 1.79 | — |
| `w3day_15` | 1613 | — | 10 | 5000 | sd-v1-5-pruned | 28.04 | 1.5 checkpoint |
| `w3day_15_light` / `w3day_14_light` | 705 / 437 | — | 2 | 5000 | v1-5-pruned / sd-v1-4 | 24.87 / 22.36 | 2-vector versions, norm still 22+ |
| `anadma1` | 1091 | — | 6 | 4000 | v1-5-pruned-emaonly | 6.84 | — |
| `JennaOrtege` | 401 | — | 9 | 1199 | model | 27.20 | — |
| `JennaOrtegeV2` | 352 | — | 1 | 19999 | v1-5-pruned | 8.29 | single vector 20000 steps |
| `scuxfi_h` | 669 | 72 | 5 | 250 | v1-5-pruned | 5.04 | Short-training high-norm anomaly sample |

The common pattern of these high-download files is: **high norm (10–28) or ultra-long steps**, meaning there's
demand for strong binding/specific base models, but overly high norm causes prompt pollution, worse
cross-base-model results, and weights that must be kept very low. Unless short/medium-long training isn't
enough, don't copy them; to reproduce, start with 3/10 vectors, native base, 1000–4000 steps and compare every
250 steps.

## Full profile of high-rated `.pt` (votes ≥ 20 or downloads ≥ 500, sorted by votes/downloads)

| File | Person | Votes / downloads | Vectors / steps | Base model | Norm | Recipe |
| --- | --- | --- | --- | --- | --- | --- |
| `emwats0n` | Emma Watson (JG) | 644 / 15324 | 4 / 140 | v1-5-pruned-emaonly | 1.00 | JG short training (15 images) |
| `koh_amberheard` | Amber Heard | 589 / 6308 | 10 / 8000 | sd-v1-5-pruned-emaonly | 11.22 | Long training |
| `eliol69` | Elizabeth Olsen | 503 / 4759 | 12 / 2999 | v1-5-pruned | 5.80 | Long training |
| `emmastone` | Emma Stone | 369 / 4291 | 2 / 7499 | sd-v1-4 | 7.07 | Old long training |
| `koh_pokimane` | Pokimane | 361 / 4581 | 10 / 2749 | sd-v1-5-pruned-emaonly | 6.30 | koh_ long training |
| `p3cruz` | Penelope Cruz | 297 / 2739 | 2 / 1000 | v1-5-pruned-emaonly | 2.35 | 18 images usual settings |
| `macfoyv12` | Mackenzie Foy | 220 / 2355 | 7 / 10999 | v1-5-pruned | 9.40 | Long training v1.2 |
| `j3nna0rt3ga` | Jenna Ortega | 186 / 2671 | 4 / 134 | v1-5-pruned-emaonly | 1.01 | JG short training (replaced 6, retrained) |
| `gg4d0t` | Gal Gadot | 175 / 2130 | 4 / 129 | v1-5-pruned-emaonly | 1.06 | JG short training |
| `amberheard` | Amber Heard | 139 / 1271 | 3 / 5299 | sd-v1-4 | 6.97 | Long training |
| `robbie3` | Margot Robbie | 130 / 1533 | 6 / 3001 | v1-5-pruned-emaonly | 7.12 | Medium-long training |
| `m3w1nst34d` | Mary Elizabeth Winstead | 129 / 1306 | 2 / 4200 | v1-5-pruned | 6.13 | 18 images |
| `alyd3bc4r` | Alycia Debnam-Carey (JG) | 84 / 850 | 5 / 1000 | v1-5-pruned-emaonly | 3.41 | JG style 18 images ×1000 steps |
| `emiliaCl1` | Emilia Clarke | 84 / 843 | 10 / 4000 | v1-5-pruned-emaonly | 7.08 | 4000-step group |
| `beccaf` | Rebecca Ferguson | 75 / 771 | 6 / 3299 | v1-5-pruned-emaonly | 6.89 | Medium-long training |
| `AnyaT_SoloTI` | Anya Taylor-Joy | 72 / 771 | 38 / 6000 | v1-5-pruned-emaonly | 8.72 | SoloTI |
| `scuxfi_h` | Dana Scully | 72 / 669 | 5 / 250 | v1-5-pruned | 5.04 | Short-training high-norm exception |
| `emilyB3` | Emily Blunt | 71 / 804 | 10 / 4000 | v1-5-pruned-emaonly | 7.00 | 4000-step group |
| `abrie_subject` | Alison Brie | 70 / 1146 | 3 / 4476 | v1-5-pruned-emaonly | 6.81 | Subject refinement (closeup+flip/crop) |
| `SamaraWeaving` | Samara Weaving | 70 / 732 | 3 / 4699 | sd-v1-4 | 6.79 | Medium-long training |
| `jessicaAlb` | Jessica Alba | 69 / 891 | 10 / 4000 | v1-5-pruned-emaonly | 6.97 | 4000-step group |
| `sydn3ysw33n3y` | Sydney Sweeney | 69 / 848 | 5 / 3000 | v1-5-pruned | 7.08 | Medium-long training |
| `emst0ne` | Emma Stone | 68 / 609 | 8 / 134 | v1-5-pruned-emaonly | 1.05 | JG short training (8 vectors) |
| `NaomiScott` | Naomi Scott | 68 / 584 | 16 / 149 | v1-5-pruned-emaonly | 1.36 | Short training high vectors |
| `Amanda_Seyfried` | Amanda Seyfried | 63 / 747 | 26 / 3001 | v1-5-pruned-emaonly | 6.99 | Large-vector long training |
| `evagr33n` | Eva Green | 52 / 735 | 8 / 4000 | v1-5-pruned-emaonly | 7.01 | 4000-step group |
| `Chz_EllaP` | Ella Purnell | 45 / 509 | 7 / 2000 | v1-5-pruned-emaonly | 10.19 | Medium-long training high norm |
| `malgillander` | Gillian Anderson | 41 / 824 | 8 / 999 | v1-5-pruned | 6.87 | Medium-long training |
| `emm4St0n3` | Emma Stone | 41 / 433 | 8 / 134 | v1-5-pruned | 1.37 | JG short training (8 vectors pruned) |
| `scarjo_subject` | Scarlett Johansson | 38 / 607 | 3 / 5433 | v2-1_512-nonema-pruned | 6.28 | Subject refinement (SD2.1, full settings) |
| `emmaSto1` | Emma Stone | 37 / 454 | 10 / 4000 | v1-5-pruned-emaonly | 7.20 | 4000-step group |
| `naomiSco1` | Naomi Scott | 36 / 413 | 10 / 4000 | v1-5-pruned-emaonly | 6.67 | 4000-step group |
| `elizaD1` | Eliza Dushku | 35 / 568 | 6 / 4000 | v1-5-pruned-emaonly | 6.99 | 4000-step group |
| `jenniferc` | Jennifer Connelly | 33 / 359 | 4 / 1675 | v1-5-pruned-emaonly | 3.97 | 24 images GA 6 |
| `vfarmiga` | Vera Farmiga | 31 / 377 | 3 / 999 | model | 7.10 | Medium-long training |
| `emmafuhrmann` | Emma Fuhrmann | 31 / 358 | 2 / 3419 | v1-5-pruned-emaonly | 5.81 | 15 images + 15 flips, 114 epochs |
| `SamaraWeaving1` | Samara Weaving | 30 / 391 | 10 / 4000 | v1-5-pruned-emaonly | 7.08 | 4000-step group |
| `Anany4P4nd3y` | Ananya Panday | 29 / 389 | 3 / 129 | v1-5-pruned | 1.07 | Ultra-short training |
| `Taylo_Swift` | Taylor Swift | 28 / 410 | 5 / 4899 | v1-5-pruned-emaonly | 2.59 | Medium-long training low norm |
| `evagreen` | Eva Green | 28 / 353 | 2 / 4179 | v1-5-pruned-emaonly | 7.74 | 40 images, lr 0.005, batch1/GA1 |
| `EvaG_SoloTI` | Eva Green | 26 / 192 | 19 / 200 | v1-5-pruned-emaonly | 1.73 | SoloTI |
| `El1z4b3thOls3n` | Elizabeth Olsen | 25 / 196 | 8 / ~140 | v1-5-pruned | 1.23 | `_HM-140` short training |
| `elizadushku` | Eliza Dushku | 24 / 348 | 2 / 1779 | v1-5-pruned-emaonly | 3.93 | 40 images, 1780 steps |
| `ElizaDchzVb` | Eliza Dushku | 23 / 80 | 5 / 1800 | v1-5-pruned-emaonly | 10.21 | Medium-long training high norm |
| `KiernanSh1pka` | Kiernan Shipka | 22 / 218 | 12 / ~145 | v1-5-pruned-emaonly | 1.12 | `_HM-145` short training |
| `Margot_Robbie_512` | Margot Robbie | 21 / 218 | 8 / 9899 | v1-5-pruned-emaonly | 13.02 | High-norm long training |
| `Eiza_Gonzalez` | Eiza Gonzalez | 20 / 217 | 6 / 1999 | v1-5-pruned-emaonly | 6.94 | Medium-long training |
| `w3day_14` | Jenna Ortega (Wednesday) | — / 8337 | 10 / 5000 | sd-v1-4 | 23.62 | 21 images, extreme norm |
| `AnaDeArm` | Ana de Armas | — / 5966 | 2 / 3999 | model | 12.16 | High download high norm |
| `anada` | Ana de Armas | — / 4178 | 4 / 30000 | v1-5-pruned | 23.50 | 30000 steps |
| `anada_emb` | Ana de Armas | — / 3121 | 8 / 7249 | sd-v1-5-pruned-emaonly | 7.82 | 7249 steps |
| `GITSKrystenR` | Krysten Ritter | — / 2665 | 2 / 1000 | sd-v1-4 | 1.79 | Medium-short training |
| `mbe11ucci` | Monica Bellucci (JG) | — / 2274 | 4 / 119 | v1-5-pruned-emaonly | 1.02 | JG short training (15 images) |
| `w3day_15` | Jenna Ortega (Wednesday) | — / 1613 | 10 / 5000 | sd-v1-5-pruned | 28.04 | 21 images, extreme norm |
| `s4lm4h4y3kv2` | Salma Hayek 90s | — / 1385 | 5 / 3000 | v1-5-pruned | 6.85 | clip skip 2→1, added images and retrained |
| `anadma1` | Ana de Armas | — / 1091 | 6 / 4000 | v1-5-pruned-emaonly | 6.84 | Medium-long training |
| `anada2` | Ana de Armas | — / 870 | 5 / 2999 | v2-1_768-ema-pruned | 8.24 | SD2.1, 20 images batch10 GA2 |
| `w3day_15_light` | Jenna Ortega (Wednesday) | — / 705 | 2 / 5000 | sd-v1-5-pruned | 24.87 | 2 vectors extreme norm |
| `p4risa` | Persian Parisa | — / 204 | 6 / 499 | v1-5-pruned-emaonly | 9.08 | 500 steps high norm |

## Selection advice (how to use this doc next time)

1. For a new person, first follow the default recipe in `training-guide.md` (JG short training: 24 images,
   4 vectors, 150 steps, native base). All 20 short-training top-voted archive entries fall at 4–8 vectors,
   130–150 steps, 15 images, norm 1.0–1.4.
2. If the short-training face isn't close enough: first raise vectors to 8 (`--vectors 8`, still 150 steps), then
   consider the 4000-step / 10-vector group, and only last 1000–11000-step long training.
3. Data gains beat tuning: high-quality closeups, flips/crops (`abrie_subject`, `emmafuhrmann`), replacing
   unideal images (`j3nna0rt3ga`) are directly confirmed by the archive.
4. Save a checkpoint every 10–25 steps during training and inspect each; `mbe11ucci` 120 vs 130 steps and v15
   25→150 steps both show intermediate steps differ noticeably.
5. clip skip uniformly 1, base model prefers native `v1-5-pruned-emaonly`; don't mix SD2.1's 1024-dim recipes
   into SD1.5.
6. High norm (>10) and ultra-long steps (>10000) are reference only; first confirm the identity strength and
   weight tolerance you need.
