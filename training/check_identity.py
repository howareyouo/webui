"""Check identity consistency of a face dataset with InsightFace embeddings.

Usage:
    venv/Scripts/python.exe training/check_identity.py training/datasets/krystal_jung
    venv/Scripts/python.exe training/check_identity.py training/datasets/krystal_jung --threshold 0.30 --quarantine

On first use InsightFace downloads a recognition model into the project's .insightface/models
(buffalo_s ~128 MB, buffalo_l ~280 MB).

Outputs in <dataset>/_review/:
    identity_check.jpg   thumbnails with green/red borders and similarity scores
    identity_scores.csv  per-image similarity to the medoid face
    suspects.txt         images below the threshold
With --quarantine, suspects are moved to _review/suspects/ (A1111 ignores subfolders).
"""

from dataset_builder.identity_check import main

if __name__ == "__main__":
    main()
