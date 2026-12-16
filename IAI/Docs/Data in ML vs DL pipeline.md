Two different things — don't conflate them.

**Reused from ML (data):**
- `unsorted_png\<1..15>\*.png` — the 505 crops
- `dataset_clean.csv` — 492 rows (roles, labels)
- `splits.csv` — group-by-clip roles
- ML report numbers (0.2607 baseline, 0.50 SMART)

**Not reused — DL needs its own code:**
ML scripts do hand-crafted features → sklearn. DL does raw images → CNN. Different pipeline, so different scripts.

| ML script | Does | DL equivalent |
|---|---|---|
| `mask.py`, `features.py` | mask → 23 geometric features | — (CNN learns from pixels) |
| `assemble.py`, `clean.py`, `scale.py` | build/clean/scale feature CSV | `DL_data.py` (images → arrays) |
| `train_models.py`, `grid_search.py` | train sklearn | `DL_cnn_custom.py`, `DL_transfer.py` |
| `evaluate_test.py`, `error_analysis.py` | ML eval | `DL_eval_test.py` |
| `predict.py`, `deploy_test.py` | ML deploy | `DL_predict.py`, `DL_deploy_test.py` |

**Why the small 0.2–0.4 scripts exist at all:**
- `config_dl.py` — every DL script imports paths/constants. Not a CLI transcript.
- `dl_manifest.py` — one-time build of the manifest (join + assertions). Re-runnable.
- `dl_freeze_baseline.py` — one-time cross-check of ML numbers. Re-runnable.

They're pipeline code: `src\` holds the code, `DL\` holds artefacts, `log-devTracker3\` holds tee output. PowerShell here-strings were just the vehicle to write the `.py`; the `.py` is the durable part. Without them, 1.1/2.x/3.x would each re-hardcode paths and re-read CSVs — drift, no single source of truth.

Nothing is "in the middle" of ML data. ML data files untouched; DL adds its own scripts.