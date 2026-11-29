# Phase 2 Artefact Index — Full ML Report

**Purpose:** Map every Phase 2 artefact to the Full ML report section(s) it feeds. Writing aid, not submitted.

**Paths:** `~` = `D:\HAN\Semester 7 Minor\billiards-game-clips\IAI`; `src/` = repo root `src\`.

---

## Section 1 — Introduction
| Source | Note |
|---|---|
| (Preliminary report §1) | Reuse, minor polish. No new Phase 2 artefact. |

---

## Section 2 — Problem statement
| Artefact | Path | Proves |
|---|---|---|
| Test plan | `Docs/test_plan.md` | Per-requirement test procedures (FR1–FR7, TR1–TR8). Closes Jeroen S2 (TR1–TR3 + FR4 test). |

---

## Section 3 — Data acquisition and exploration
| Artefact | Path | Proves |
|---|---|---|
| Scaler comparison table | `scaler_compare.csv` | StandardScaler == MinMaxScaler for RF (Δ=0.000). |
| Scaler comparison figure | `figures/2.8_scaler_compare.png` | Visual evidence of scale-invariance. Closes Jeroen S6 (preprocessing 3→4). |
| (Preliminary report §3) | — | Reuse for all EDA, features, dead features, splits. |

---

## Section 4 — Feedback FROM another team
| Artefact | Path | Note |
|---|---|---|
| Jeroen's feedback xlsx | `FT-8_preliminary_ML_report feedback.xlsx` | Instructor feedback, not peer-team. Caveat in prose. |

---

## Section 5 — Feedback TO another team
| Artefact | Path | Note |
|---|---|---|
| Peer-review sheet (ours) | **pending upload** | User to supply. Do not fabricate. |

---

## Section 6 — Model selection, training, validation
| Artefact | Path | Proves |
|---|---|---|
| Baseline CV table | `logs/2.2_cv_baseline.txt` | 3-model comparison at baseline (svc/knn/rf). |
| Grid search summary | `logs/2.4_grid_search.txt` | Best params per model. |
| Grid search per-split | `2.4_cv_results_{svc,knn,rf}.csv` | Sensitivity spread (RF flat, SVC wide). |
| Val confusion matrices | `figures/cm_val_{svc,knn,rf}.png` | Per-class val behaviour (L16 shift evidence). |
| Val per-class reports | `logs/2.5_classification_report_*.txt` | Precision/recall/F1 per class on val. |
| Val summary | `val_summary.csv` | Val macro-F1 per model. |
| Selection note | `2.6_selection_note.txt` | Argued choice of rf + override trail. |
| Selected model JSON | `2.6_selected_model.json` | Locked hyperparameters. |
| Learning curves (rf, svc) | `figures/2.7-lc_{rf,svc}.png` | Overfit benign; rf tail rising, svc flat. |
| Learning curves log | `logs/2.7-learning_curves.txt` | Numeric table backing the figure. |
| Scaler comparison | `figures/2.8_scaler_compare.png` | Preprocessing neutrality. |
| **Test confusion matrix** | `figures/3.2-cm_test.png` | **The honest headline result.** |
| **Test per-class report** | `logs/3.2-classification_report.txt` | Per-class failure pattern (12-magnet, 9/10/13 structural). |
| **Test summary** | `3.2-test_summary.csv` | macro-F1 = 0.2607, SMART FAIL. |
| Error pairs CSV | `3.3-error_pairs.csv` | Top-20 off-diagonal cells. |
| Error pairs figure | `figures/3.3-error_pairs.png` | Visual ranking of confusions. |
| Error analysis log | `logs/3.3-error_analysis.txt` | Known-pair verdicts, structural vs shift split. |
| Unit test log | `logs/5.1-unit_test.txt` | 13/13 pass — pipeline correctness formalised. |

---

## Section 7 — Deploy and test
| Artefact | Path | Proves |
|---|---|---|
| Final pipeline | `models/3.1-final_pipeline.joblib` | Deployable artefact. |
| Feature names | `models/3.1-final_feature_names.json` | Feature order preserved. |
| Predict smoke batch | `4.1-batch_output.csv` | 82/82 processed; 1→5 sink reproduced. |
| Deploy results table | `4.4-deploy_results.csv` | 15/15 FR/TR PASS. |
| Deploy results log | `logs/4.4-deploy_results.txt` | Detail + 4.5 unexpected behaviour. |
| Per-class montage | `figures/4.4-TR2_sample_per_class.png` | TR2 visual evidence. |

---

## Section 8 — Conclusion
Synthesises §6 and §7. No new artefacts. Consumes 3.2, 3.3, 4.5 for results-vs-SMART and limitations (L16, L18, L19).

---

## Section 9 — References
Reuse preliminary references. Add any new sources cited in §6–8.

---

## Code appendix
| Snippet | Path | Why |
|---|---|---|
| Persistence + reload check | `src/finalize_model.py` | TR7 reproducibility |
| Inference wrapper | `src/predict.py` | Feature-order discipline, FR4 reject path |
| Error diagnostics | `src/error_analysis.py` | Post-hoc, sealed-test-respecting |
| Deploy harness | `src/deploy_test.py` | AST static scan, automated FR/TR |
| Pipeline unit test | `src/test_pipeline.py` | 13-test contract |

---

## Coverage audit
Every §6 and §7 requirement has at least one artefact. Every artefact is cited exactly once. No orphan files.