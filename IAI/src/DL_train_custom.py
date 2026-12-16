"""2.2 - Custom CNN group CV (LeaveOneGroupOut on clip_id within train)."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.metrics import f1_score, accuracy_score

from DL_data import load_manifest, load_image
from DL_augment import augment_image, plan_augmentation
from DL_cnn_custom import build_custom_cnn, compile_custom


def set_seeds(seed):
    import random
    random.seed(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)


def build_fold_arrays(tr_df, va_df, val_clip, size):
    """Load + per-fold augment. Labels returned 0-indexed (0..14) for Keras."""
    X_tr_orig = np.stack([load_image(p, size) for p in tr_df["rel_path"]], axis=0)
    y_tr_orig = tr_df["label"].to_numpy(np.int32) - 1          # 1..15 -> 0..14
    X_va = np.stack([load_image(p, size) for p in va_df["rel_path"]], axis=0)
    y_va = va_df["label"].to_numpy(np.int32) - 1               # 1..15 -> 0..14

    counts = tr_df["label"].value_counts().to_dict()
    plan = plan_augmentation(counts)

    X_parts = [X_tr_orig]
    y_parts = [y_tr_orig]
    for cid in C.CLASS_IDS:                                    # cid 1..15 (orig)
        idx = np.where(y_tr_orig == (cid - 1))[0]              # find class cid
        if len(idx) == 0:
            continue
        n_orig = len(idx)
        n_add = max(0, plan[cid]["target"] - n_orig)
        if n_add == 0:
            continue
        rng = np.random.default_rng(C.SEED + 100000 + cid * 13 + val_clip * 7)
        aug_imgs = np.empty((n_add, size, size, 3), dtype=np.float32)
        for i in range(n_add):
            aug_imgs[i] = augment_image(X_tr_orig[idx[i % n_orig]], rng)
        X_parts.append(aug_imgs)
        y_parts.append(np.full(n_add, cid - 1, dtype=np.int32))

    X_tr = np.concatenate(X_parts, axis=0)
    y_tr = np.concatenate(y_parts, axis=0)
    return X_tr, y_tr, X_va, y_va, plan


def main():
    print("== 2.2 CUSTOM CNN GROUP CV ==")
    set_seeds(C.SEED)

    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)
    groups = train["clip_id"].to_numpy()
    unique_clips = sorted(set(groups.tolist()))
    print(f"train rows: {len(train)}  clips: {unique_clips}")
    print(f"n folds (LeaveOneGroupOut): {len(unique_clips)}")

    logo = LeaveOneGroupOut()
    fold_reports = []
    fold_histories = []
    t_start = time.time()

    for fold_idx, (tr_idx, va_idx) in enumerate(logo.split(train, groups=groups)):
        val_clip = int(groups[va_idx[0]])
        tr_df = train.iloc[tr_idx].reset_index(drop=True)
        va_df = train.iloc[va_idx].reset_index(drop=True)
        train_clips = sorted([int(c) for c in tr_df["clip_id"].unique()])

        print(f"\n=== FOLD {fold_idx+1}/{len(unique_clips)} : val_clip={val_clip} ===")
        set_seeds(C.SEED + fold_idx)

        t0 = time.time()
        X_tr, y_tr, X_va, y_va, plan = build_fold_arrays(
            tr_df, va_df, val_clip, C.IMG_SIZE_CUSTOM)
        t_aug = time.time() - t0

        missing_tr = [c for c in C.CLASS_IDS if (y_tr == (c - 1)).sum() == 0]
        missing_va = [c for c in C.CLASS_IDS if (y_va == (c - 1)).sum() == 0]
        print(f"  train clips: {train_clips}  n_train_orig={len(tr_df)}  "
              f"n_train_aug={len(X_tr)}  n_val={len(X_va)}  aug_time={t_aug:.1f}s")
        if missing_tr: print(f"  [WARN] absent in train: {missing_tr}")
        if missing_va: print(f"  [WARN] absent in val  : {missing_va}")

        model = build_custom_cnn()
        compile_custom(model)

        callbacks = [
            tf.keras.callbacks.EarlyStopping(
                monitor="val_macro_f1", mode="max",
                patience=5, restore_best_weights=True, verbose=0),
            tf.keras.callbacks.ReduceLROnPlateau(
                monitor="val_macro_f1", mode="max",
                factor=0.5, patience=3, min_lr=1e-5, verbose=0),
        ]

        t1 = time.time()
        history = model.fit(
            X_tr, y_tr, validation_data=(X_va, y_va),
            epochs=30, batch_size=32,
            callbacks=callbacks, verbose=0,
        )
        t_fit = time.time() - t1

        val_mf1 = history.history.get("val_macro_f1", [])
        best_epoch = int(np.argmax(val_mf1)) + 1 if val_mf1 else 0
        best_val_mf1 = float(max(val_mf1)) if val_mf1 else 0.0

        y_pred0 = model.predict(X_va, verbose=0).argmax(-1)    # 0..14
        y_pred1 = y_pred0 + 1                                  # 1..15
        y_va1   = y_va + 1                                     # 1..15
        fold_macro = float(f1_score(y_va1, y_pred1,
                                    labels=list(range(1, 16)),
                                    average="macro", zero_division=0))
        fold_acc = float(accuracy_score(y_va1, y_pred1))
        per_class = f1_score(y_va1, y_pred1, labels=list(range(1, 16)),
                             average=None, zero_division=0)
        n_zero = int((per_class == 0).sum())

        print(f"  epochs_run={len(history.history.get('loss', []))}  "
              f"best_epoch={best_epoch}  best_val_macro_f1={best_val_mf1:.4f}  "
              f"fit_time={t_fit:.1f}s")
        print(f"  fold macro-F1 (sklearn): {fold_macro:.4f}")
        print(f"  fold accuracy          : {fold_acc:.4f}")
        print(f"  per-class F1 zeros     : {n_zero}/15")

        fold_reports.append({
            "fold": fold_idx + 1,
            "val_clip": val_clip,
            "train_clips": train_clips,
            "n_train_orig": int(len(tr_df)),
            "n_train_aug": int(len(X_tr)),
            "n_val": int(len(X_va)),
            "epochs_run": int(len(history.history.get("loss", []))),
            "best_epoch": int(best_epoch),
            "best_val_macro_f1": float(best_val_mf1),
            "fold_macro_f1": fold_macro,
            "fold_accuracy": fold_acc,
            "n_zero_f1": n_zero,
            "missing_train": missing_tr,
            "missing_val": missing_va,
        })
        fold_histories.append({
            "fold": fold_idx + 1,
            "val_clip": val_clip,
            "loss": [float(x) for x in history.history.get("loss", [])],
            "val_loss": [float(x) for x in history.history.get("val_loss", [])],
            "accuracy": [float(x) for x in history.history.get("accuracy", [])],
            "val_accuracy": [float(x) for x in history.history.get("val_accuracy", [])],
            "macro_f1": [float(x) for x in history.history.get("macro_f1", [])],
            "val_macro_f1": [float(x) for x in history.history.get("val_macro_f1", [])],
        })

    mf1s = [r["fold_macro_f1"] for r in fold_reports]
    accs = [r["fold_accuracy"] for r in fold_reports]
    print("\n=== AGGREGATE (LeaveOneGroupOut) ===")
    print(f"macro-F1 mean = {np.mean(mf1s):.4f}  std = {np.std(mf1s):.4f}")
    print(f"accuracy mean = {np.mean(accs):.4f}  std = {np.std(accs):.4f}")
    print(f"fold macro-F1s: {[round(x, 4) for x in mf1s]}")

    out_path = Path(C.DL_LOGS_DIR) / "2.2_histories.json"
    out_path.write_text(json.dumps({
        "fold_reports": fold_reports,
        "fold_histories": fold_histories,
    }, indent=2), encoding="utf-8")
    print(f"\nwrote {out_path}  (consumed by 2.5 learning curves)")

    print(f"\ntotal wall time: {time.time() - t_start:.1f}s")
    print("\nPASS")


if __name__ == "__main__":
    main()