"""3.4 - Transfer learning HP search (fine-tune lr, unfreeze depth)."""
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

UNFREEZE_GRID = [30, 50]
LR_GRID = [1e-6, 1e-5, 3e-5]

def set_seeds(seed):
    import random
    random.seed(seed); np.random.seed(seed); tf.random.set_seed(seed)

def build_fold_arrays(tr_df, va_df, val_clip, size):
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
    return (np.concatenate(X_parts, axis=0),
            np.concatenate(y_parts, axis=0), X_va, y_va, plan)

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

def run_stage(model, lr, X_tr, y_tr, X_va, y_va, epochs=50, patience=8):
    compile_transfer(model, lr=lr, optimizer="adam")
    callbacks = [
        tf.keras.callbacks.EarlyStopping(monitor="val_macro_f1", mode="max",
                                         patience=patience,
                                         restore_best_weights=True, verbose=0),
        tf.keras.callbacks.ReduceLROnPlateau(monitor="val_macro_f1", mode="max",
                                             factor=0.5, patience=4,
                                             min_lr=1e-7, verbose=0),
    ]
    return model.fit(X_tr, y_tr, validation_data=(X_va, y_va),
                     epochs=epochs, batch_size=16,
                     callbacks=callbacks, verbose=0)

def main():
    print("== 3.4 TRANSFER LEARNING HP SEARCH ==")
    set_seeds(C.SEED)
    t_start = time.time()

    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)
    groups = train["clip_id"].to_numpy()
    unique_clips = sorted(set(groups.tolist()))
    print(f"train rows: {len(train)}  clips: {unique_clips}")

    grid = [{"unfreeze_last_n": unf, "lr": lr}
            for unf in UNFREEZE_GRID for lr in LR_GRID]
    print(f"grid: {len(grid)} fine-tune configs + 1 frozen baseline "
          f"= {len(grid) + 1} configs total")
    print(f"  unfreeze_last_n: {UNFREEZE_GRID}")
    print(f"  fine_tune_lr   : {LR_GRID}")

    logo = LeaveOneGroupOut()
    config_results = {"frozen": []}
    for g in grid:
        config_results[(g["unfreeze_last_n"], g["lr"])] = []

    for fold_idx, (tr_idx, va_idx) in enumerate(logo.split(train, groups=groups)):
        val_clip = int(groups[va_idx[0]])
        tr_df = train.iloc[tr_idx].reset_index(drop=True)
        va_df = train.iloc[va_idx].reset_index(drop=True)
        train_clips = sorted([int(c) for c in tr_df["clip_id"].unique()])
        print(f"\n=== FOLD {fold_idx+1}/3 : val_clip={val_clip} "
              f"(train clips {train_clips}) ===")

        t0 = time.time()
        X_tr, y_tr, X_va, y_va, plan = build_fold_arrays(
            tr_df, va_df, val_clip, C.IMG_SIZE_TRANSFER)
        print(f"  arrays: n_train_aug={len(X_tr)}  n_val={len(X_va)}  "
              f"aug_time={time.time()-t0:.1f}s")

        # Stage 1 (frozen) once per fold
        set_seeds(C.SEED + fold_idx)
        m1 = build_transfer_model(unfreeze_last_n=0)
        t1 = time.time()
        h1 = run_stage(m1, lr=1e-3, X_tr=X_tr, y_tr=y_tr, X_va=X_va, y_va=y_va)
        fm1, fa1, nz1 = eval_fold(m1, X_va, y_va)
        be1 = int(np.argmax(h1.history.get("val_macro_f1", [0]))) + 1
        ep1 = len(h1.history.get("loss", []))
        print(f"  [stage1 frozen] fold_macro={fm1:.4f}  acc={fa1:.4f}  "
              f"best_ep={be1}  ep={ep1}  time={time.time()-t1:.1f}s")
        config_results["frozen"].append({
            "fold": fold_idx + 1, "val_clip": val_clip,
            "fold_macro_f1": fm1, "fold_accuracy": fa1,
            "n_zero_f1": nz1, "best_epoch": be1, "epochs_run": ep1,
        })
        stage1_weights = m1.get_weights()

        # Stage 2 for each fine-tune config
        for g in grid:
            unf = g["unfreeze_last_n"]; lr = g["lr"]
            key = (unf, lr)
            set_seeds(C.SEED + fold_idx + 100 + unf)
            m2 = build_transfer_model(unfreeze_last_n=unf)
            m2.set_weights(stage1_weights)
            t2 = time.time()
            h2 = run_stage(m2, lr=lr, X_tr=X_tr, y_tr=y_tr,
                           X_va=X_va, y_va=y_va)
            fm2, fa2, nz2 = eval_fold(m2, X_va, y_va)
            be2 = int(np.argmax(h2.history.get("val_macro_f1", [0]))) + 1
            ep2 = len(h2.history.get("loss", []))
            print(f"  [unf={unf:>2d} lr={lr:.0e}] fold_macro={fm2:.4f}  "
                  f"acc={fa2:.4f}  best_ep={be2}  ep={ep2}  "
                  f"time={time.time()-t2:.1f}s")
            config_results[key].append({
                "fold": fold_idx + 1, "val_clip": val_clip,
                "fold_macro_f1": fm2, "fold_accuracy": fa2,
                "n_zero_f1": nz2, "best_epoch": be2, "epochs_run": ep2,
            })

    # Aggregate
    print("\n=== AGGREGATE (LeaveOneGroupOut) ===")
    summary = []
    for key, results in config_results.items():
        folds = [r["fold_macro_f1"] for r in results]
        mean = float(np.mean(folds))
        std = float(np.std(folds))
        if key == "frozen":
            label = "frozen (unf=0, stage1 lr=1e-3)"
            unf_val = 0; lr_val = None
        else:
            unf_val, lr_val = key
            label = f"unf={unf_val:>2d} lr={lr_val:.0e}"
        summary.append({
            "key": str(key), "label": label,
            "unfreeze_last_n": unf_val, "lr": lr_val,
            "folds": folds, "mean": mean, "std": std,
        })

    summary_sorted = sorted(summary, key=lambda r: r["mean"], reverse=True)
    print(f"\n{'rank':>5}  {'config':<35}  {'mean':>7}  {'std':>7}  folds")
    for rank, r in enumerate(summary_sorted, 1):
        print(f"{rank:>5}  {r['label']:<35}  {r['mean']:>7.4f}  "
              f"{r['std']:>7.4f}  {[round(x, 4) for x in r['folds']]}")

    best = summary_sorted[0]
    print(f"\n=== BEST CONFIG ===")
    print(f"  {best['label']}")
    print(f"  mean={best['mean']:.4f}  std={best['std']:.4f}")
    print(f"  folds={[round(x, 4) for x in best['folds']]}")

    out_path = Path(C.DL_LOGS_DIR) / "3.4_transfer_search.json"
    out_path.write_text(json.dumps({
        "unfreeze_grid": UNFREEZE_GRID,
        "lr_grid": LR_GRID,
        "grid_size": len(grid),
        "config_results": {str(k): v for k, v in config_results.items()},
        "summary": summary,
        "summary_sorted": summary_sorted,
        "best": best,
    }, indent=2), encoding="utf-8")
    print(f"\nwrote {out_path}")

    if best["key"] == "frozen":
        best_params = {"unfreeze_last_n": 0, "lr": 1e-3,
                       "optimizer": "adam", "stage": "frozen_only"}
    else:
        best_params = {"unfreeze_last_n": int(best["unfreeze_last_n"]),
                       "lr": float(best["lr"]),
                       "optimizer": "adam", "stage": "fine_tune"}
    bp_path = Path(C.DL_MODELS_DIR) / "best_params_transfer.json"
    bp_path.write_text(json.dumps({
        "config": best_params,
        "mean_macro_f1": best["mean"],
        "std_macro_f1": best["std"],
        "fold_macro_f1": best["folds"],
    }, indent=2), encoding="utf-8")
    print(f"wrote {bp_path}")

    print(f"\ntotal wall time: {time.time() - t_start:.1f}s")
    print("\nPASS")

if __name__ == "__main__":
    main()