# DL Test Plan (DL report Section 5)

## 1. Model under test

| Field | Value |
|---|---|
| Selected model | transfer (from 4.1) |
| Model path | `DL\models\transfer_model.keras` |
| Preproc JSON | `DL\models\transfer_preproc.json` |
| Input shape | 96 x 96 x 3 |
| Preproc | float32 /255 standard [0,1]; `Rescaling(2,-1)` INSIDE model |
| Model size | 23.53 MB (24,099.7 KB) |
| Reload delta | 0.000e+00 (verified at 3.5) |
| Wrapper | `src\DL_predict.py` (`predict_crop`, `batch_predict`) |
| FR4 reject | `mask_is_usable` from ML `mask.py` (imported at 5.1) |

## 2. Sealed test set (one-shot)

- Clip 1, 119 crops, 15 classes (from `DL_manifest.csv`, role = `test`)
- Already evaluated at 4.3 (one-shot, no retune):
  - macro-F1 = 0.7933
  - accuracy = 0.8571
  - min per-class F1 = 0.0000 (C10)
  - n_zero_f1 classes = 1 (C10)
- ML sealed test baseline: 0.2607 (acc 0.3025)
- SMART target: 0.50 (PASS by +0.293)

## 3. Functional Requirements (FR1-FR7)

| ID | Requirement | Test method | Pass criterion | Prior evidence |
|---|---|---|---|---|
| FR1 | Classify one crop into exactly one of {1..15} | batch_predict on 119 test crops | 100% non-rejected crops labelled in 1..15 | 4.3 confirmed 119/119 |
| FR2 | Report 15x15 test confusion matrix | confusion_matrix(labels=1..15) -> PNG | CM PNG exists, sum(diag)+sum(off-diag)=119 | 4.3-cm_test_dl.png exists |
| FR3 | Per-class P/R/F1 + macro-F1 | classification_report(labels=1..15, zero_division=0) | report txt + macro-F1 = 0.7933 | 4.3-classification_report.txt |
| FR4 | Reject crops without legible numeral | 5 non-numeral probes via predict_crop | >=1 reject, label = -1, status = mask_unusable | 5.1 FR4 import enabled (mask.py); 5.4 to exercise |
| FR5 | CPU-only inference, no cloud/network | AST scan of src\*.py | 0 network imports (urllib, requests, socket, http.client, ftplib, paramiko, transformers-downloads) | 5.4 to run |
| FR6 | Reproducible group-by-clip split | manifest vs splits.csv comparison | 0 role mismatches; 245/128/119 | 0.3 + 4.3 PASS |
| FR7 | Emit 15-element class probability vector | predict_crop proba shape + sum | shape (15,), sum ≈ 1.0 | 5.1 smoke: (15,), sum=1.0000 |

## 4. Technical Requirements (TR1-TR8)

| ID | Requirement | Test method | Pass criterion | Prior evidence |
|---|---|---|---|---|
| TR1 | Input = cropped PNG from 1080p source | load 20 test crops via preprocess_crop | 20/20 load, 20/20 correct path | 4.3 loaded 119/119 |
| TR2 | Fixed overhead viewpoint, single cloth colour | per-class montage (ML figure 4.4-TR2) | visual check confirms 15/15 | inherited from ML (same source data) |
| TR3 | Pinned env (py 3.11, TF 2.15, numpy 1.26, sklearn 1.4) | python --version + import versions | exact match: 3.11.9, TF 2.15.1, numpy 1.26.4, sklearn 1.4.2 | 0.1 confirmed |
| TR4 | Test set >= 1 per class, 15/15 classes | manifest test label counts | min >= 1, 15 classes present | 4.3: test support min=1 (C7) |
| TR5 | Inference <= 1000 ms per crop on CPU | timing loop N=50 predict_crop | median AND p95 <= 1000 ms | 4.1: 65.10 / 70.51 ms (PASS) |
| TR6 | No cloud dependency train or test | AST scan (same as FR5) | 0 network imports | 5.4 to run |
| TR7 | Model reload deterministic | reload transfer_model.keras, predict 5 rows, max|Δ| | < 1e-6 | 3.5: 0.000e+00 |
| TR8 | Model size <= 200 MB | file stat | <= 200 MB | 23.53 MB (PASS) |

## 5. Test execution plan (harness at 5.3)

| Test group | Harness step | Data source |
|---|---|---|
| FR1, FR2, FR3, FR7 | batch_predict over 119 test crops; recompute CM + report; verify proba vector | DL_manifest role=test |
| FR4 | 5 non-numeral probes (ML's FR4 probes, reused) via predict_crop | ML's 4.4 probes (same 5 crops) |
| FR5, TR6 | AST walk over src\*.py; look for network-related imports | src\*.py |
| FR6 | manifest role counts vs splits.csv role counts | DL_manifest + splits.csv |
| TR1 | load first 20 test crops via preprocess_crop | manifest test first 20 |
| TR2 | per-class montage figure (reuse ML 4.4-TR2 or regenerate) | 15 classes, 1 sample each |
| TR3 | print python --version, tf, keras, numpy, sklearn, cv2 versions | venv |
| TR4 | test label histogram | manifest test role |
| TR5 | 50× predict_crop timing on test/val crops; median + p95 | val or test first 50 |
| TR7 | reload transfer_model.keras; predict 5 fixed crops; max abs delta | transfer_model.keras |
| TR8 | os.stat transfer_model.keras size | file |
| REPRO | batch_predict over all 119 test crops -> macro-F1 must equal 0.7933 | 4.3 reference |

## 6. Known results (from prior steps; harness re-verifies)

| Metric | Value | Source |
|---|---|---|
| Transfer test macro-F1 | 0.7933 | 4.3 |
| Transfer test accuracy | 0.8571 | 4.3 |
| Transfer test n_zero_f1 | 1 (C10) | 4.3 |
| Transfer inference median | 65.10 ms | 4.1 |
| Transfer inference p95 | 70.51 ms | 4.1 |
| Transfer model size | 23.53 MB | 3.5 / 4.1 |
| Transfer reload delta | 0.000e+00 | 3.5 |
| Transfer input shape | (96, 96, 3) | 3.5 |
| FR4 mask import | enabled | 5.1 |
| FR7 proba sum | 1.0000 | 5.1 smoke |

## 7. Pass verdict criteria

- ALL FR1-FR7 and TR1-TR8 must PASS -> deployment-ready.
- REPRO test: batch_predict over 119 test crops -> macro-F1 must equal 0.7933 exactly (bit-for-bit reproducibility through the wrapper).
- FR4 test: >= 1 reject among 5 non-numeral probes (ML 4.4 had 5/5).
- Any FAIL is recorded as FAIL and blocks deployment. No retune after 4.3.

## 8. Not tested in 5.4 (documented limits)

- External data (other billiard sets, cameras, cloth colours, lighting)
- Adversarial inputs
- Multi-camera / multi-cloth setups
- Latency under load / concurrency
- Memory footprint beyond file size
- Softmax calibration (over-confidence noted in 3.6; not tested here)

These are recorded in `IAI-gpt-devtracker3-4.5-unexpected_behavior.txt`
(LIMITATIONS section).

## 9. References

- 0.5 DL problem statement: `Docs\DL_problem_statement.md`
- 4.3 sealed test: `DL\logs\4.3-test_summary.csv`, `4.3-classification_report.txt`
- 4.1 model selection: `DL\models\selected_dl_model.json`
- 3.5 transfer persist: `DL\models\transfer_preproc.json`
- 5.1 wrapper: `src\DL_predict.py`