# DL Problem Statement and Requirements (DL report Section 2)

## 1. SMART objective (DL)

Train a convolutional classifier that, given a single cropped image region of
one numbered billiard ball from the fixed overhead camera, predicts the ball's
numeral as one of 15 classes {1..15}.

Success on the sealed 119-crop test set (clip 1, never used for training or
model selection):

- macro-averaged F1 >= 0.50 (SMART floor), AND
- macro-F1 strictly greater than the classical-ML baseline 0.2607, AND
- per-class precision, recall and F1 reported for all 15 classes.

Constraints: CPU-only inference; no network access at train or test; fixed
overhead viewpoint and single cloth colour (same source data as ML).

Why 0.50 macro-F1: 15 classes, 8.6:1 train imbalance. Accuracy is dominated by
fat classes; macro-F1 weights every class equally and exposes thin-class
failure. 0.50 is 7.5x random (1/15). It is a floor; the real bar is beating
ML 0.2607, which collapsed under cross-clip scale shift.

Baseline to beat: ML sealed-test macro-F1 = 0.2607 (accuracy 0.3025;
6 zero-F1 classes). ML CV 0.7193 was leaky (row-level KFold on grouped data).
ML val 0.3425 (clip 5) and test 0.2607 (clip 1) both shifted.

## 2. Functional requirements (prioritised)

| ID  | Requirement | Priority | Test method | Pass criterion |
|-----|-------------|----------|-------------|----------------|
| FR1 | Classify one crop into exactly one of {1..15} | Critical | deploy batch on 119 test crops | 100% non-rejected labelled in 1..15 |
| FR2 | Report 15x15 test confusion matrix | Critical | evaluate_dl_test one-shot | CM PNG exists |
| FR3 | Report per-class precision/recall/F1 + macro-F1 | Critical | classification_report | report txt + macro-F1 computed |
| FR4 | Reject crops without a legible numeral | High | 5 non-numeral probes via dl_predict | >=1 reject, predicted_label = -1, status mask_unusable |
| FR5 | CPU-only inference, no cloud/network | High | AST scan of src/*.py | 0 network imports |
| FR6 | Reproducible group-by-clip split | High | manifest re-read vs splits.csv | identical roles, 0 mismatch |
| FR7 | Emit 15-element class probability vector | Nice | batch proba rows | len=15, sum ~= 1 |

## 3. Technical requirements (prioritised)

| ID  | Requirement | Priority | Test method | Pass criterion |
|-----|-------------|----------|-------------|----------------|
| TR1 | Input = cropped PNG from 1080p source | Critical | 20 test crops load | 20/20 load + 20/20 correct path |
| TR2 | Fixed overhead viewpoint, single cloth colour | Critical | per-class montage | 15/15 visual check (artefact + manual) |
| TR3 | Pinned env (Py 3.11, TF 2.15/Keras 2, numpy 1.26, sklearn 1.4) | Critical | version print | versions match pins |
| TR4 | Test set >= 1 per class, 15/15 classes | High | manifest test counts | min >= 1, 15 classes |
| TR5 | Inference <= 1000 ms per crop on CPU | High | timing loop N=50 | median and p95 <= 1000 ms |
| TR6 | No cloud dependency train or test | High | AST scan (same as FR5) | 0 network imports |
| TR7 | Model reload deterministic | High | reload + predict 5 rows | max abs delta proba < 1e-6 |
| TR8 | Model size <= 200 MB | Nice | file size | <= 200 MB |

## 4. Basis for practical evaluation

Every FR and TR above is paired with a measurement and a pass criterion.
Tests are finalised before running and executed in Section 5 of the DL
devtracker (dl_deploy_test.py). Results recorded to
dl\deploy_results_dl.csv and the step log. SMART objective judged once on the
sealed test at 4.3; no retune after that line.

## 5. Mapping to DL report

- This file -> DL report Section 2 (problem statement + requirements).
- FR/TR IDs align with ML report IDs (FR1-FR7, TR1-TR8) so DL and ML
  deployments are directly comparable; only thresholds/measurements differ.
- Baseline numbers cited from log 0.4 cross-check and config_dl.
