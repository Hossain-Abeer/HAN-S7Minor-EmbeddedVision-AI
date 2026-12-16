"""2.3 - Custom CNN hyperparameter search on LeaveOneGroupOut."""
import sys, json, time, itertools
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.metrics import f1_score

from DL_data import load_manifest, load_image
from DL_augment import augment_image, plan_augmentation
from DL_cnn_custom import build_custom_cnn, compile_custom

def set_seeds(seed):
    import random
    random.seed(seed); np.random.seed(seed); tf.random.set_seed(seed)

def build_fold_arrays_cached():
    """Build X_tr,y_tr,X_va,y_va per fold once; reuse across configs."""
    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)
    groups = train["clip_id"].to_numpy()
    logo = LeaveOneGroupOut()
    folds = []
    for fold_idx, (tr_idx, va_idx) in enumerate(logo.split(train, groups=groups)):
        tr_df = train.iloc[tr_idx].reset_index(drop=True)
        va_df = train.iloc[va_idx].reset_index(drop=True)
        val_clip = int(groups[va_idx[0]])
        X_tr_orig = np.stack([load_image(p, C.IMG_SIZE_CUSTOM)
                              for p in tr_df["rel_path"]], axis=0)
        y_tr_orig = tr_df["label"].to_numpy(np.int32) - 1
        X_va = np.stack([load_image(p, C.IMG_SIZE_CUSTOM)
                         for p in va_df["rel_path"]], axis=0)
        y_va = va_df["label"].to_numpy(np.int32) - 1
        counts = tr_df["label"].value_counts().to_dict()
        plan = plan_augmentation(counts)
        X_parts = [X_tr_orig]; y_parts = [y_tr_orig]
        for cid in C.CLASS_IDS:
            idx = np.where(y_tr_orig == cid - 1)[0]
            if len(idx) == 0: continue
            n_add = max(0, plan[cid]["target"] - len(idx))
            if n_add == 0: continue
            rng = np.random.default_rng(C.SEED + 100000 + cid*13 + val_clip*7)
            aug_imgs = np.empty((n_add, C.IMG_SIZE_CUSTOM, C.IMG_SIZE_CUSTOM, 3),
                                dtype=np.float32)
            for i in range(n_add):
                aug_imgs[i] = augment_image(X_tr_orig[idx[i % len(idx)]], rng)
            X_parts.append(aug_imgs)
            y_parts.append(np.full(n_add, cid - 1, dtype=np.int32))
        X_tr = np.concatenate(X_parts, axis=0)
        y_tr = np.concatenate(y_parts, axis=0)
        folds.append({
            "fold": fold_idx + 1, "val_clip": val_clip,
            "train_clips": sorted(int(c) for c in tr_df["clip_id"].unique()),
            "n_train_orig": int(len(tr_df)), "n_train_aug": int(len(X_tr)),
            "n_val": int(len(X_va)),
            "X_tr": X_tr, "y_tr": y_tr, "X_va": X_va, "y_va": y_va,
        })
    return folds

def run_one_fold(fold, cfg, seed_offset):
    set_seeds(C.SEED + seed_offset)
# [2.3] run_one_fold: build model with fixed dropout (2.1 defaults 0.3 / 0.2).
# Dropout was originally proposed as a search axis but the 2.1 build_custom_cnn
# signature was not extended, so dropout stays hardcoded at 0.3 / 0.2; grid
# varies lr, batch_size, optimizer only.
#     model = build_custom_cnn(dropout1=cfg["dropout1"],
#                              dropout2=cfg["dropout2"])
    model = build_custom_cnn()
    compile_custom(model, lr=cfg["lr"], optimizer=cfg["optimizer"])
    callbacks = [
        tf.keras.callbacks.EarlyStopping(monitor="val_macro_f1", mode="max",
                                         patience=5, restore_best_weights=True,
                                         verbose=0),
        tf.keras.callbacks.ReduceLROnPlateau(monitor="val_macro_f1", mode="max",
                                             factor=0.5, patience=3,
                                             min_lr=1e-5, verbose=0),
    ]
    hist = model.fit(fold["X_tr"], fold["y_tr"],
                     validation_data=(fold["X_va"], fold["y_va"]),
                     epochs=50, batch_size=cfg["batch_size"],
                     callbacks=callbacks, verbose=0)
    y_pred1 = model.predict(fold["X_va"], verbose=0).argmax(-1) + 1
    y_va1 = fold["y_va"] + 1
    f1 = float(f1_score(y_va1, y_pred1,
                        labels=list(range(1, 16)),
                        average="macro", zero_division=0))
    best_ep = int(np.argmax(hist.history.get("val_macro_f1", [0]))) + 1
    best_val = float(max(hist.history.get("val_macro_f1", [0])))
    return {"fold_macro_f1": f1, "best_epoch": best_ep,
            "best_val_macro_f1": best_val,
            "epochs_run": int(len(hist.history.get("loss", [])))}

def main():
    print("== 2.3 CUSTOM CNN HYPERPARAMETER SEARCH ==")
    t_start = time.time()

    lr_grid    = [1e-3, 3e-4]
    batch_grid = [16, 32]
    opt_grid   = ["adam", "sgd"]
# [2.3] main: dropout removed from grid dict — 2.1 defaults 0.3 / 0.2 used in
# run_one_fold; not a search axis (kept for 2.4 final fit tuning if needed).
#     dropout1, dropout2 = 0.3, 0.2   # fixed for search; tune in 2.4 if needed
#
#     grid = [{"lr": lr, "batch_size": bs,
#              "dropout1": dropout1, "dropout2": dropout2,
#              "optimizer": opt}
#             for lr, bs, opt in itertools.product(lr_grid, batch_grid, opt_grid)]
    grid = [{"lr": lr, "batch_size": bs, "optimizer": opt}
            for lr, bs, opt in itertools.product(lr_grid, batch_grid, opt_grid)]
    print(f"grid size: {len(grid)} configs")

    print("caching fold arrays (one load+aug per fold)...")
    t0 = time.time()
    folds = build_fold_arrays_cached()
    print(f"  cached {len(folds)} folds in {time.time()-t0:.1f}s")

    results = []
    for gi, cfg in enumerate(grid):
        t1 = time.time()
        fold_f1s = []
        fold_details = []
        for fi, fold in enumerate(folds):
            r = run_one_fold(fold, cfg, seed_offset=fi * 100)
            fold_f1s.append(r["fold_macro_f1"])
            fold_details.append(r)
        mean_f1 = float(np.mean(fold_f1s))
        std_f1 = float(np.std(fold_f1s))
        results.append({
            "config": cfg, "fold_macro_f1": fold_f1s,
            "mean_macro_f1": mean_f1, "std_macro_f1": std_f1,
            "fold_details": fold_details,
        })
        print(f"[{gi+1:02d}/{len(grid)}] lr={cfg['lr']} bs={cfg['batch_size']} "
              f"opt={cfg['optimizer']}  mean={mean_f1:.4f} std={std_f1:.4f}  "
              f"folds={[round(x,3) for x in fold_f1s]}  "
              f"time={time.time()-t1:.1f}s")

    results_sorted = sorted(results, key=lambda r: r["mean_macro_f1"], reverse=True)
    best = results_sorted[0]

    print("\n=== TOP 5 CONFIGS ===")
    for r in results_sorted[:5]:
        c = r["config"]
        print(f"  mean={r['mean_macro_f1']:.4f} std={r['std_macro_f1']:.4f}  "
              f"folds={[round(x,3) for x in r['fold_macro_f1']]}  "
              f"lr={c['lr']} bs={c['batch_size']} opt={c['optimizer']}")

    print("\n=== BEST CONFIG ===")
    print(json.dumps(best["config"], indent=2))

    search_out = Path(C.DL_LOGS_DIR) / "2.3_custom_search.json"
    search_out.write_text(json.dumps({
        "grid_size": len(grid), "results": results,
        "results_sorted": results_sorted, "best": best,
    }, indent=2), encoding="utf-8")
    print(f"wrote {search_out}")

    bp = Path(C.DL_MODELS_DIR) / "best_params_custom.json"
    bp.write_text(json.dumps({
        "config": best["config"],
        "mean_macro_f1": best["mean_macro_f1"],
        "std_macro_f1": best["std_macro_f1"],
        "fold_macro_f1": best["fold_macro_f1"],
    }, indent=2), encoding="utf-8")
    print(f"wrote {bp}")

    print(f"\ntotal wall time: {time.time() - t_start:.1f}s")
    print("\nPASS")

if __name__ == "__main__":
    main()