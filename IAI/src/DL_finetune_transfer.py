"""3.3 - Transfer learning fine-tune stage (2-stage per fold, unfreeze last N)."""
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
from DL_transfer_mobilenet import build_transfer_model, compile_transfer

UNFREEZE_LAST_N = 30
FINE_TUNE_LR = 1e-5

def set_seeds(seed):
    import random
    random.seed(seed); np.random.seed(seed); tf.random.set_seed(seed)

def build_fold_arrays(tr_df, va_df, val_clip, size):
    """Same per-fold aug as 3.2, at 96x96."""
    X_tr_orig = np.stack([load_image(p, size) for p in tr_df["rel_path"]], axis=0)
    y_tr_orig = tr_df["label"].to_numpy(np.int32) - 1
    X_va = np.stack([load_image(p, size) for p in va_df["rel_path"]], axis=0)
    y_va = va_df["label"].to_numpy(np.int32) - 1
    counts = tr_df["label"].value_counts().to_dict()
    plan = plan_augmentation(counts)
    X_parts = [X_tr_orig]; y_parts = [y_tr_orig]
    for cid in C.CLASS_IDS:
        idx = np.where(y_tr_orig == cid - 1)[0]
        if len(idx) == 0: continue
        n_add = max(0, plan[cid]["target"] - len(idx))
        if n_add == 0: continue
        rng = np.random.default_rng(C.SEED + 100000 + cid * 13 + val_clip * 7)
        aug_imgs = np.empty((n_add, size, size, 3), dtype=np.float32)
        for i in range(n_add):
            aug_imgs[i] = augment_image(X_tr_orig[idx[i % len(idx)]], rng)
        X_parts.append(aug_imgs)
        y_parts.append(np.full(n_add, cid - 1, dtype=np.int32))
    X_tr = np.concatenate(X_parts, axis=0)
    y_tr = np.concatenate(y_parts, axis=0)
    return X_tr, y_tr, X_va, y_va, plan

def eval_fold(model, X_va, y_va):
    y_pred1 = model.predict(X_va, verbose=0).argmax(-1) + 1
    y_va1 = y_va + 1
    fold_macro = float(f1_score(y_va1, y_pred1,
                                labels=list(range(1, 16)),
                                average="macro", zero_division=0))
    fold_acc = float(accuracy_score(y_va1, y_pred1))
    per_class = f1_score(y_va1, y_pred1, labels=list(range(1, 16)),
                         average=None, zero_division=0)
    n_zero = int((per_class == 0).sum())
    return fold_macro, fold_acc, n_zero

def run_stage(model, lr, optimizer, X_tr, y_tr, X_va, y_va,
              epochs=50, patience=8):
    compile_transfer(model, lr=lr, optimizer=optimizer)
    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_macro_f1", mode="max",
            patience=patience, restore_best_weights=True, verbose=0),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_macro_f1", mode="max",
            factor=0.5, patience=4, min_lr=1e-7, verbose=0),
    ]
    return model.fit(X_tr, y_tr, validation_data=(X_va, y_va),
                     epochs=epochs, batch_size=16,
                     callbacks=callbacks, verbose=0)

def main():
    print("== 3.3 TRANSFER FINE-TUNE STAGE ==")
    set_seeds(C.SEED)
    t_start = time.time()

    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)
    groups = train["clip_id"].to_numpy()
    unique_clips = sorted(set(groups.tolist()))
    print(f"train rows: {len(train)}  clips: {unique_clips}")
    print(f"unfreeze_last_n: {UNFREEZE_LAST_N}")
    print(f"fine-tune lr   : {FINE_TUNE_LR}")

    logo = LeaveOneGroupOut()
    fold_results = []

    for fold_idx, (tr_idx, va_idx) in enumerate(logo.split(train, groups=groups)):
        val_clip = int(groups[va_idx[0]])
        tr_df = train.iloc[tr_idx].reset_index(drop=True)
        va_df = train.iloc[va_idx].reset_index(drop=True)
        train_clips = sorted([int(c) for c in tr_df["clip_id"].unique()])

        print(f"\n=== FOLD {fold_idx+1}/3 : val_clip={val_clip} ===")

        t0 = time.time()
        X_tr, y_tr, X_va, y_va, plan = build_fold_arrays(
            tr_df, va_df, val_clip, C.IMG_SIZE_TRANSFER)
        t_aug = time.time() - t0
        print(f"  train clips={train_clips}  n_train_aug={len(X_tr)}  "
              f"n_val={len(X_va)}  aug_time={t_aug:.1f}s")

        # ---- Stage 1: frozen base (equivalent to 3.2) ----
        print("  -- stage 1: frozen base, lr=1e-3 --")
        set_seeds(C.SEED + fold_idx)
        m1 = build_transfer_model(unfreeze_last_n=0)
        t1 = time.time()
        h1 = run_stage(m1, lr=1e-3, optimizer="adam",
                       X_tr=X_tr, y_tr=y_tr, X_va=X_va, y_va=y_va)
        t_fit1 = time.time() - t1
        fm1, fa1, nz1 = eval_fold(m1, X_va, y_va)
        be1 = int(np.argmax(h1.history.get("val_macro_f1", [0]))) + 1
        ep1 = len(h1.history.get("loss", []))
        print(f"    epochs_run={ep1}  best_ep={be1}  "
              f"fold_macro={fm1:.4f}  acc={fa1:.4f}  n_zero={nz1}/15  "
              f"fit_time={t_fit1:.1f}s")

        # ---- Stage 2: fine-tune (unfreeze last N, lr=1e-5) ----
        print(f"  -- stage 2: unfreeze last {UNFREEZE_LAST_N}, "
              f"lr={FINE_TUNE_LR} --")
        set_seeds(C.SEED + fold_idx + 100)
        m2 = build_transfer_model(unfreeze_last_n=UNFREEZE_LAST_N)
        m2.set_weights(m1.get_weights())

        # verify weight copy (head weights + base all identical at this point)
        w1 = m1.get_weights(); w2 = m2.get_weights()
        max_delta = max(float(np.abs(a - b).max()) for a, b in zip(w1, w2))
        print(f"    weight copy max|delta|: {max_delta:.3e}")
        assert max_delta < 1e-7, f"weight copy failed: delta={max_delta}"

        t2 = time.time()
        h2 = run_stage(m2, lr=FINE_TUNE_LR, optimizer="adam",
                       X_tr=X_tr, y_tr=y_tr, X_va=X_va, y_va=y_va)
        t_fit2 = time.time() - t2
        fm2, fa2, nz2 = eval_fold(m2, X_va, y_va)
        be2 = int(np.argmax(h2.history.get("val_macro_f1", [0]))) + 1
        ep2 = len(h2.history.get("loss", []))
        print(f"    epochs_run={ep2}  best_ep={be2}  "
              f"fold_macro={fm2:.4f}  acc={fa2:.4f}  n_zero={nz2}/15  "
              f"fit_time={t_fit2:.1f}s")

        delta_macro = fm2 - fm1
        print(f"    delta (fine-tune - frozen): {delta_macro:+.4f}")

        fold_results.append({
            "fold": fold_idx + 1, "val_clip": val_clip,
            "train_clips": train_clips,
            "n_train_aug": int(len(X_tr)), "n_val": int(len(X_va)),
            "stage1": {"fold_macro_f1": fm1, "fold_accuracy": fa1,
                       "n_zero_f1": nz1, "best_epoch": be1,
                       "epochs_run": ep1},
            "stage2": {"fold_macro_f1": fm2, "fold_accuracy": fa2,
                       "n_zero_f1": nz2, "best_epoch": be2,
                       "epochs_run": ep2},
            "delta": float(delta_macro),
        })

    s1 = [r["stage1"]["fold_macro_f1"] for r in fold_results]
    s2 = [r["stage2"]["fold_macro_f1"] for r in fold_results]
    print("\n=== AGGREGATE (LeaveOneGroupOut) ===")
    print(f"frozen   (unf= 0): mean={np.mean(s1):.4f}  std={np.std(s1):.4f}  "
          f"folds={[round(x, 4) for x in s1]}")
    print(f"fine-tune(unf={UNFREEZE_LAST_N:>2d}): mean={np.mean(s2):.4f}  "
          f"std={np.std(s2):.4f}  folds={[round(x, 4) for x in s2]}")
    print(f"delta mean       : {np.mean(s2) - np.mean(s1):+.4f}")

    # reference 3.2 (should match stage 1)
    h32_path = Path(C.DL_LOGS_DIR) / "3.2_histories.json"
    if h32_path.exists():
        h32 = json.loads(h32_path.read_text(encoding="utf-8"))
        ref = [r["fold_macro_f1"] for r in h32["fold_reports"]]
        print(f"\n3.2 reference    : mean={np.mean(ref):.4f}  "
              f"std={np.std(ref):.4f}  folds={[round(x, 4) for x in ref]}")
        print("  (stage 1 should match — same seeds, same data, same config)")

    out_path = Path(C.DL_LOGS_DIR) / "3.3_finetune.json"
    out_path.write_text(json.dumps({
        "unfreeze_last_n": UNFREEZE_LAST_N,
        "fine_tune_lr": FINE_TUNE_LR,
        "fold_results": fold_results,
        "aggregate": {
            "frozen_mean": float(np.mean(s1)),
            "frozen_std": float(np.std(s1)),
            "finetuned_mean": float(np.mean(s2)),
            "finetuned_std": float(np.std(s2)),
            "delta_mean": float(np.mean(s2) - np.mean(s1)),
        }
    }, indent=2), encoding="utf-8")
    print(f"\nwrote {out_path}")

    print(f"\ntotal wall time: {time.time() - t_start:.1f}s")
    print("\nPASS")

if __name__ == "__main__":
    main()
    