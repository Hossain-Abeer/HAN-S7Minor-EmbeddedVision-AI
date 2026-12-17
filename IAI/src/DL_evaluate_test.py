"""4.3 - Sealed test evaluation (clip 1, 119 crops, ONE shot)."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import pandas as pd
import tensorflow as tf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (confusion_matrix, classification_report,
                              f1_score, accuracy_score)

from DL_data import load_manifest, load_image
from DL_cnn_custom import MacroF1


def main():
    print("== 4.3 SEALED TEST EVALUATION (clip 1, 119 crops) ==")
    t_start = time.time()

    # ---- Load selected model ----
    sel_path = Path(C.DL_MODELS_DIR) / "selected_dl_model.json"
    sel = json.loads(sel_path.read_text())
    model_path = Path(sel["model_path"])
    preproc_path = Path(sel["preproc_path"])
    print(f"selected model : {sel['selected']}")
    print(f"model path     : {model_path}")
    print(f"preproc path   : {preproc_path}")

    preproc = json.loads(preproc_path.read_text())
    input_size = int(preproc["input_shape"][0])
    print(f"input_size     : {input_size}")
    print(f"preproc        : {preproc['preproc']}")

    model = tf.keras.models.load_model(
        str(model_path), compile=False,
        custom_objects={"MacroF1": MacroF1})
    print(f"model loaded   : {model.name} "
          f"({model_path.stat().st_size / 1024:.1f} KB)")

    # ---- Load TEST crops (clip 1, 119) — SEALED, one shot ----
    manifest = load_manifest()
    test_df = manifest[manifest["role"] == "test"].reset_index(drop=True)
    print(f"\ntest crops     : {len(test_df)} "
          f"(clip_ids: {sorted(test_df['clip_id'].unique().tolist())})")

    X_test = np.stack([load_image(p, input_size)
                       for p in test_df["rel_path"]], axis=0)
    y_test = test_df["label"].to_numpy(np.int32)  # 1..15
    print(f"X_test shape   : {X_test.shape}  dtype={X_test.dtype}")

    # ---- ONE-SHOT prediction ----
    t0 = time.time()
    proba = model.predict(X_test, verbose=0)
    t_pred = time.time() - t0
    y_pred = proba.argmax(-1) + 1   # 0..14 -> 1..15
    print(f"\nprediction time: {t_pred:.2f}s (no retuning, one shot)")

    # ---- Metrics ----
    acc = float(accuracy_score(y_test, y_pred))
    macro_f1 = float(f1_score(y_test, y_pred,
                              labels=list(range(1, 16)),
                              average="macro", zero_division=0))
    per_class_f1 = f1_score(y_test, y_pred,
                            labels=list(range(1, 16)),
                            average=None, zero_division=0)
    n_zero_f1 = int((per_class_f1 == 0).sum())
    min_class_f1 = float(per_class_f1.min())

    print(f"\n=== METRICS ===")
    print(f"macro-F1 (15 class)   : {macro_f1:.4f}")
    print(f"accuracy              : {acc:.4f}")
    print(f"n_zero_f1 classes     : {n_zero_f1}/15")
    print(f"min per-class F1      : {min_class_f1:.4f}")

    # ---- Compare to ML baseline + SMART ----
    ml_macro = C.ML_TEST_MACRO_F1     # 0.2607
    smart = C.ML_SMART_TARGET          # 0.50
    delta_ml = macro_f1 - ml_macro
    smart_pass = macro_f1 >= smart

    print(f"\n=== COMPARISON ===")
    print(f"ML sealed test (0.2607) : {ml_macro:.4f}")
    print(f"DL sealed test          : {macro_f1:.4f}")
    print(f"DL - ML                 : {delta_ml:+.4f}")
    print(f"SMART target            : {smart:.4f}")
    print(f"SMART verdict           : {'PASS' if smart_pass else 'FAIL'}")

    # ---- Confusion matrix ----
    cm = confusion_matrix(y_test, y_pred, labels=list(range(1, 16)))

    fig, ax = plt.subplots(figsize=(12, 11))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(15))
    ax.set_yticks(range(15))
    ax.set_xticklabels(range(1, 16), fontsize=9)
    ax.set_yticklabels(range(1, 16), fontsize=9)
    ax.set_xlabel("predicted class", fontsize=11)
    ax.set_ylabel("true class", fontsize=11)
    ax.set_title(
        f"DL transfer sealed test CM (clip 1, n={len(y_test)})\n"
        f"macro-F1={macro_f1:.4f}  acc={acc:.4f}  "
        f"SMART={'PASS' if smart_pass else 'FAIL'}",
        fontsize=11)
    for i in range(15):
        for j in range(15):
            v = int(cm[i, j])
            if v > 0:
                color = "white" if v > cm.max() * 0.6 else "black"
                ax.text(j, i, str(v), ha="center", va="center",
                        fontsize=8, color=color)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    plt.tight_layout()
    cm_path = Path(C.DL_FIG_DIR) / "4.3-cm_test_dl.png"
    cm_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(cm_path, dpi=140)
    plt.close(fig)
    print(f"\nwrote {cm_path} ({cm_path.stat().st_size} B)")

    # ---- Classification report ----
    cr = classification_report(y_test, y_pred,
                               labels=list(range(1, 16)),
                               zero_division=0)
    cr_path = Path(C.DL_LOGS_DIR) / "4.3-classification_report.txt"
    cr_path.write_text(cr, encoding="utf-8")
    print(f"wrote {cr_path}")
    print("\n-- classification report --")
    print(cr)

    # ---- Test summary CSV ----
    summary = {
        "model": sel["selected"],
        "n_test": int(len(y_test)),
        "macro_f1": macro_f1,
        "accuracy": acc,
        "min_class_f1": min_class_f1,
        "n_zero_f1": n_zero_f1,
        "ml_baseline_macro_f1": ml_macro,
        "delta_vs_ml": delta_ml,
        "smart_target": smart,
        "smart_pass": smart_pass,
    }
    csv_path = Path(C.DL_LOGS_DIR) / "4.3-test_summary.csv"
    pd.DataFrame([summary]).to_csv(csv_path, index=False)
    print(f"\nwrote {csv_path}")

    # ---- Test report (narrative) ----
    report_lines = [
        "=" * 76,
        "4.3 SEALED TEST EVALUATION - DL TRANSFER MODEL",
        "=" * 76,
        f"model           : {sel['selected']}",
        f"model path      : {model_path}",
        f"test set        : clip 1, n={len(y_test)} (sealed; one shot)",
        "",
        "METRICS:",
        f"  macro-F1 (15 class) : {macro_f1:.4f}",
        f"  accuracy            : {acc:.4f}",
        f"  min per-class F1    : {min_class_f1:.4f}",
        f"  n_zero_f1 classes   : {n_zero_f1}/15",
        "",
        "COMPARISON:",
        f"  ML sealed test      : {ml_macro:.4f} (acc 0.3025)",
        f"  DL sealed test      : {macro_f1:.4f} (acc {acc:.4f})",
        f"  DL - ML             : {delta_ml:+.4f}",
        f"  SMART target 0.50   : {'PASS' if smart_pass else 'FAIL'}",
        "",
        "PER-CLASS F1:",
    ]
    for i, cid in enumerate(range(1, 16)):
        report_lines.append(f"  C{cid:2d}: {per_class_f1[i]:.4f}")
    report_lines += [
        "",
        "NOTE: this is the ONLY evaluation on clip 1. No retune after this line.",
        "=" * 76,
    ]
    report_path = Path(C.DL_LOGS_DIR) / "4.3-test_report.txt"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"wrote {report_path}")

    print(f"\ntotal wall time: {time.time() - t_start:.1f}s")
    print("\nPASS")


if __name__ == "__main__":
    main()