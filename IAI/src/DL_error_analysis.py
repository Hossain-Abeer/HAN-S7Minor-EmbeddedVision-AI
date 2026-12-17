"""4.4 - DL error analysis (test confusion, ML vs DL comparison)."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, f1_score

from DL_data import load_manifest, load_image
from DL_cnn_custom import MacroF1

ML_STRUCTURAL = [9, 10, 13]
ML_SHIFT_ONLY = [5, 7, 15]
ML_VAL_ONLY   = [2, 4, 8]
ML_ZERO_F1    = [5, 7, 9, 10, 13, 15]

CHECK_PAIRS = [(6, 9), (9, 6), (4, 9), (9, 4), (11, 1), (1, 11),
               (2, 5), (5, 2), (3, 4), (4, 3),
               (13, 12), (12, 13), (10, 12), (12, 10)]


def main():
    print("== 4.4 DL ERROR ANALYSIS ==")

    sel = json.loads(
        (Path(C.DL_MODELS_DIR) / "selected_dl_model.json").read_text())
    preproc = json.loads(Path(sel["preproc_path"]).read_text())
    input_size = int(preproc["input_shape"][0])
    model = tf.keras.models.load_model(
        str(sel["model_path"]), compile=False,
        custom_objects={"MacroF1": MacroF1})
    print(f"model      : {sel['selected']}")
    print(f"input_size : {input_size}")

    m = load_manifest()
    test_df = m[m["role"] == "test"].reset_index(drop=True)
    val_df = m[m["role"] == "val"].reset_index(drop=True)
    print(f"test: {len(test_df)}  val: {len(val_df)}")

    X_test = np.stack([load_image(p, input_size)
                       for p in test_df["rel_path"]], axis=0)
    y_test = test_df["label"].to_numpy(np.int32)
    X_val = np.stack([load_image(p, input_size)
                      for p in val_df["rel_path"]], axis=0)
    y_val = val_df["label"].to_numpy(np.int32)

    pred_test = model.predict(X_test, verbose=0).argmax(-1) + 1
    pred_val = model.predict(X_val, verbose=0).argmax(-1) + 1

    labels = list(range(1, 16))
    cm = confusion_matrix(y_test, pred_test, labels=labels)

    # ---- Top-20 off-diagonal test confusions ----
    print("\n-- TOP-20 OFF-DIAGONAL TEST CONFUSIONS (true -> pred) --")
    off_diag = []
    for i in range(15):
        for j in range(15):
            if i != j and cm[i, j] > 0:
                off_diag.append((int(cm[i, j]), i+1, j+1))
    off_diag.sort(reverse=True)
    for k, (count, t, p) in enumerate(off_diag[:20], 1):
        print(f"  {k:2d}. C{t:2d} -> C{p:2d} : {count}")

    # ---- Class-12 sink check ----
    print("\n-- CLASS-12 SINK CHECK --")
    c12_pred = int((pred_test == 12).sum())
    c12_correct = int(((pred_test == 12) & (y_test == 12)).sum())
    c12_prec = c12_correct / c12_pred if c12_pred > 0 else 0.0
    print(f"DL C12 predictions : {c12_pred}")
    print(f"DL C12 correct     : {c12_correct}")
    print(f"DL C12 precision   : {c12_prec:.4f}")
    print(f"ML reference       : 26 preds / 6 correct / P=0.231")
    print(f"\nsources of C12 predictions (true -> C12):")
    for i in range(15):
        if cm[i, 11] > 0:
            print(f"  C{i+1:2d} -> C12 : {cm[i, 11]}")

    # ---- Per-class F1 on val and test ----
    f1_test = f1_score(y_test, pred_test, labels=labels,
                       average=None, zero_division=0)
    f1_val = f1_score(y_val, pred_val, labels=labels,
                      average=None, zero_division=0)
    supp_val = [int((y_val == c).sum()) for c in labels]
    supp_test = [int((y_test == c).sum()) for c in labels]

    # ---- Failure category classification (ML 3.3 method) ----
    print("\n-- FAILURE CATEGORIES (ML 3.3 method) --")
    structural, shift_only, val_only, healthy = [], [], [], []
    print(f"{'class':>6}  {'val_supp':>8}  {'val_F1':>8}  "
          f"{'test_supp':>9}  {'test_F1':>8}  {'category':>12}")
    for cid in labels:
        tf1 = float(f1_test[cid-1])
        vf1 = float(f1_val[cid-1])
        if tf1 == 0 and vf1 == 0:
            cat = "structural"; structural.append(cid)
        elif tf1 == 0 and vf1 > 0:
            cat = "shift-only"; shift_only.append(cid)
        elif tf1 > 0 and vf1 == 0:
            cat = "val-only"; val_only.append(cid)
        else:
            cat = "healthy"; healthy.append(cid)
        print(f"C{cid:>5d}  {supp_val[cid-1]:>8d}  {vf1:>8.4f}  "
              f"{supp_test[cid-1]:>9d}  {tf1:>8.4f}  {cat:>12}")

    print(f"\nDL structural : {structural}")
    print(f"DL shift-only : {shift_only}")
    print(f"DL val-only   : {val_only}")
    print(f"DL healthy    : {healthy}")
    print(f"\nML reference (from ML 3.3):")
    print(f"  structural : {ML_STRUCTURAL}")
    print(f"  shift-only : {ML_SHIFT_ONLY}")
    print(f"  val-only   : {ML_VAL_ONLY}")

    # ---- ML zero-F1 class recovery ----
    print("\n-- ML ZERO-F1 CLASS RECOVERY (ML test F1=0 -> DL test F1) --")
    print(f"{'class':>6}  {'ML test':>8}  {'DL val':>8}  {'DL test':>8}")
    for cid in ML_ZERO_F1:
        print(f"C{cid:>5d}  {0.0:>8.4f}  {f1_val[cid-1]:>8.4f}  "
              f"{f1_test[cid-1]:>8.4f}")

    # ---- Specific pair checks ----
    print("\n-- SPECIFIC PAIR CHECKS (L6/L7 + DL-specific) --")
    for (t, p) in CHECK_PAIRS:
        cnt = int(cm[t-1, p-1])
        if cnt > 0:
            print(f"  C{t:2d} -> C{p:2d} : {cnt}")

    print("\n-- DL-specific pairs with count >= 2 --")
    for count, t, p in off_diag:
        if count >= 2:
            print(f"  C{t:2d} -> C{p:2d} : {count}")

    # ---- Figure ----
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))

    top = off_diag[:20]
    if top:
        lbls = [f"C{t}->C{p}" for _, t, p in top]
        cnts = [c for c, _, _ in top]
        y_pos = np.arange(len(top))
        axes[0].barh(y_pos, cnts, color="tab:red")
        axes[0].set_yticks(y_pos)
        axes[0].set_yticklabels(lbls, fontsize=9)
        axes[0].invert_yaxis()
        axes[0].set_xlabel("count")
        axes[0].set_title(
            "Top-20 off-diagonal test confusions\n(true -> predicted)",
            fontsize=10)
        for i, c in enumerate(cnts):
            axes[0].text(c + 0.1, i, str(c), va="center", fontsize=8)

    x = np.arange(len(ML_ZERO_F1))
    width = 0.35
    ml_vals = [0.0] * len(ML_ZERO_F1)
    dl_vals = [float(f1_test[c-1]) for c in ML_ZERO_F1]
    axes[1].bar(x - width/2, ml_vals, width, label="ML test",
                color="tab:gray")
    axes[1].bar(x + width/2, dl_vals, width, label="DL test",
                color="tab:blue")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([f"C{c}" for c in ML_ZERO_F1])
    axes[1].set_ylabel("F1")
    axes[1].set_ylim([0, 1.05])
    axes[1].set_title(
        "ML zero-F1 classes: ML vs DL test F1", fontsize=10)
    axes[1].legend(fontsize=9)
    axes[1].grid(axis="y", alpha=0.3)
    for i, c in enumerate(ML_ZERO_F1):
        if dl_vals[i] > 0:
            axes[1].text(x[i] + width/2, dl_vals[i] + 0.02,
                         f"{dl_vals[i]:.2f}",
                         ha="center", fontsize=8)

    plt.tight_layout()
    out = Path(C.DL_FIG_DIR) / "4.4-error_pairs.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"\nwrote {out} ({out.stat().st_size} B)")
    print("\nPASS")


if __name__ == "__main__":
    main()