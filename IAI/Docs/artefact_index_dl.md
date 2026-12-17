# DL Artefact Index

## Purpose
Maps every DL pipeline artefact to (a) the DL report section it supports and
(b) the claim it proves. Report writer cites this index for Sec 1-Sec 6.

## Path legend
- `src\`      : D:\HAN\Semester 7 Minor\HAN-S7Minor-EmbeddedVision-AI\IAI\src
- `Docs\`     : D:\HAN\Semester 7 Minor\HAN-S7Minor-EmbeddedVision-AI\IAI\Docs
- `DL\`       : D:\HAN\Semester 7 Minor\billiards-game-clips\IAI\DL
- `DL\log-devTracker3\` : ...\IAI\DL\log-devTracker3\   (all logs, per-step notes, deploy results)
- (tee logs)  : DL\log-devTracker3\log-devtracker3-<subsec>.txt

## Sec 1 Introduction

| Artefact | Path | What it proves |
|---|---|---|
| DL problem statement | `Docs\DL_problem_statement.md` | Scope, SMART 0.50, FR1-7, TR1-8 |
| ML baseline fact | `DL\log-devTracker3\0.4_ml_baseline.txt` | ML 0.2607 test / 0.3425 val / 6 zero-F1 classes |
| ML reference | (Full ML report, Sec 6-8) | The bar to beat (0.2607) |

## Sec 2 Problem statement

| Artefact | Path | What it proves |
|---|---|---|
| DL problem statement | `Docs\DL_problem_statement.md` | SMART + FR1-7 + TR1-8 + pass criteria |
| DL test plan | `Docs\test_plan_dl.md` | FR/TR execution plan + methods |

## Sec 3 Data augmentation and preprocessing

| Artefact | Path | What it proves |
|---|---|---|
| Manifest (data contract) | `DL\manifest\DL_manifest.csv` | 492 crops, 245/128/119, 15 classes, clip_id |
| Manifest build log | `DL\log-devTracker3\log-devtracker3-0.3.txt` | Data contract validated |
| Loader | `src\DL_data.py` | BGR→RGB, resize, /255 standard |
| Augmentation policy | `src\DL_augment.py` (+ `config_dl.AUG_*`) | rot ±10°, scale 0.85-1.15, translate 8%, no flips |
| Augmentation grid | `DL\figures\aug_preview\aug_preview_grid.png` | 15 classes × (1 orig + 5 aug) |
| Aug per-class rows | `DL\figures\aug_preview\aug_preview_C01..C15.png` | One row per class |
| Preprocessing before/after | `DL\figures\preprocess_before_after.png` | BGR→RGB→resize→/255→aug visually |
| Preprocessing stats | `DL\log-devTracker3\1.5_preprocess.txt` | Pixel stats per stage |
| tf.data pipeline | `src\DL_dataset_tf.py` | Augmentation in training loop |
| Balance report | tee `log-devtracker3-1.6.txt` | orig 245→783, imbalance 8.6→4.3 |

## Sec 4 CNN architecture, training, validation

### Custom CNN family (2.1-2.6)

| Artefact | Path | What it proves |
|---|---|---|
| Model definition | `src\DL_cnn_custom.py` | 3×(Conv-BN-ReLU-MaxPool) + GAP + Dense(15) |
| Model summary | tee `log-devtracker3-2.1.txt` | 103,375 params (404 KB) |
| CV trainer | `src\DL_train_custom.py` | LeaveOneGroupOut 3-fold |
| CV results | `DL\log-devTracker3\2.2_histories.json` | Per-fold macro-F1/acc/loss histories |
| CV baseline | tee `log-devtracker3-2.2.txt` | mean 0.3164 ±0.3869 (collapse on 2 folds) |
| HP search | `src\DL_search_custom.py` | 8 configs (lr × bs × opt) |
| HP results | `DL\log-devTracker3\2.3_custom_search.json` | best sgd bs16 lr1e-3 (0.6099) |
| Best params | `DL\models\best_params_custom.json` | winning config |
| Final fit | `src\DL_finalize_custom.py` | Full 245 → 783, 11 epochs |
| Final model | `DL\models\custom_cnn.keras` | 872.7 KB, reload 0.0 |
| Final preproc | `DL\models\custom_cnn_preproc.json` | input 64, /255, config |
| Learning curve script | `src\DL_learning_curve_custom.py` | Per-fold training dynamics |
| Learning curve fig | `DL\figures\custom_learning_curve.png` | fold-2 coalescence vs collapse |
| Activation viz | `src\DL_activations_custom.py` | conv1/conv2 top-8 channels |
| Activation figs | `DL\figures\custom_activations_{conv1,conv2,overview}.png` | conv1 sees numeral strokes |

### Transfer learning family (3.1-3.6)

| Artefact | Path | What it proves |
|---|---|---|
| Model definition | `src\DL_transfer_mobilenet.py` | MobileNetV2 frozen + GAP + Dense(15), 96×96 |
| Model summary | tee `log-devtracker3-3.1.txt` | 2.28M params / 19K trainable |
| CV trainer (frozen) | `src\DL_train_transfer.py` | 3-fold LOGO, 96×96 |
| CV results | `DL\log-devTracker3\3.2_histories.json` | mean 0.7019 ±0.0614 |
| Fine-tune | `src\DL_finetune_transfer.py` | unfreeze 30, lr 1e-5, 2-stage |
| Fine-tune results | `DL\log-devTracker3\3.3_finetune.json` | mean 0.7168 (all 3 folds ↑) |
| HP search | `src\DL_search_transfer.py` | unf × lr grid (6 configs) |
| HP results | `DL\log-devTracker3\3.4_transfer_search.json` | best unf=50 lr=1e-5 (0.7283) |
| Best params | `DL\models\best_params_transfer.json` | winning config |
| Final fit | `src\DL_finalize_transfer.py` | 2-stage, 11+8 epochs, full train |
| Final model | `DL\models\transfer_model.keras` | 23.5 MB, reload 0.0 |
| Final preproc | `DL\models\transfer_preproc.json` | input 96, /255 + Rescaling inside |
| Grad-CAM | `src\DL_gradcam_transfer.py` | 3 val samples (high-correct / median / confident-wrong) |
| Grad-CAM figs | `DL\figures\transfer_gradcam*.png` | Attention maps (3×3 raw, coarse) |

### Model selection (4.1)

| Artefact | Path | What it proves |
|---|---|---|
| Selection script | `src\DL_model_selection.py` | 8-metric comparison + per-crop timing |
| Selection result | `DL\models\selected_dl_model.json` | transfer selected (+0.118 CV mean) |

### Sealed test (4.3-4.5)

| Artefact | Path | What it proves |
|---|---|---|
| Test evaluation | `src\DL_evaluate_test.py` | One-shot on 119 clip-1 crops |
| Test summary CSV | `DL\log-devTracker3\4.3-test_summary.csv` | macro-F1 0.7933, acc 0.8571, SMART PASS |
| Classification report | `DL\log-devTracker3\4.3-classification_report.txt` | Per-class P/R/F1 (C10=0 persistent) |
| Test report | `DL\log-devTracker3\4.3-test_report.txt` | Narrative |
| Confusion matrix | `DL\figures\4.3-cm_test_dl.png` | 15×15 CM, 17 errors, concentrated |
| Error analysis | `src\DL_error_analysis.py` | Top-20 pairs, failure taxonomy |
| Error pairs fig | `DL\figures\4.4-error_pairs.png` | Top-20 bar + ML zero recovery |
| Unexpected behaviour | `IAI-gpt-devtracker3-4.5-unexpected_behavior.txt` | Deviations, CV/test gap, 12 limitations |

## Sec 5 Deploy and test

| Artefact | Path | What it proves |
|---|---|---|
| Predict wrapper | `src\DL_predict.py` | predict_crop, batch_predict, FR4 mask reject |
| Test plan | `Docs\test_plan_dl.md` | FR1-7, TR1-8 spec with pass criteria |
| Test harness | `src\DL_deploy_test.py` | 16 tests via wrapper |
| Test results CSV | `DL\log-devTracker3\deploy_results_dl.csv` | 16/16 PASS, REPRO 0.7933 |
| Test results narrative | `DL\log-devTracker3\5.3_deploy_results.txt` | Per-test measured vs target |
| CM re-confirmation | `DL\figures\5.3-cm_test_dl.png` | sum 119, matches 4.3 |
| Classification report | `DL\log-devTracker3\5.3-classification_report.txt` | Per-class matches 4.3 |
| Deploy notes | `IAI-gpt-devtracker3-5.3-deploy_test_harness-notes_unexpected_behavior.txt` | BOM fix, FR4 weak probes, timing variance |

## Sec 6 Conclusion

| Artefact | Path | What it proves |
|---|---|---|
| Sealed test summary | `DL\log-devTracker3\4.3-test_summary.csv` | 0.7933 vs ML 0.2607 (3.04×) |
| Error pattern | `DL\log-devTracker3\4.3-classification_report.txt` + `4.4-error_pairs.png` | C10 structural, C13 pattern loss |
| Limitations | `IAI-gpt-devtracker3-4.5-unexpected_behavior.txt` | 12 limits (thin classes, resolution, colour bias) |
| Deploy proof | `DL\log-devTracker3\deploy_results_dl.csv` | 16/16 PASS, REPRO = 4.3 bit-for-bit |
| ML comparison | (Full ML report, Sec 6-8) | 0.2607 baseline, class-12 sink, 6 zero-F1 |

## Code appendices

All DL source: `src\DL_*.py` + `src\config_dl.py`.
Key modules: `DL_data.py`, `DL_augment.py`, `DL_cnn_custom.py`,
`DL_transfer_mobilenet.py`, `DL_evaluate_test.py`, `DL_predict.py`,
`DL_deploy_test.py`.

## Log-devTracker3 reference

Each step's tee log: `DL\log-devTracker3\log-devtracker3-<subsec>.txt`
(subsec 0.1-5.3). Small per-step notes: `0.3_manifest.txt`,
`0.4_ml_baseline.txt`, `1.5_preprocess.txt`, plus
`IAI-gpt-devtracker3-0.5b-*`, `-4.5-unexpected_behavior.txt`,
`-5.3-deploy_test_harness-notes_unexpected_behavior.txt`.
