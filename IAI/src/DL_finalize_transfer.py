"""3.5 - Final transfer learning fit (2-stage) + persist."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf
from sklearn.metrics import f1_score, accuracy_score

from DL_data import load_manifest, load_image
from DL_augment import augment_image, plan_augmentation
from DL_transfer_mobilenet import build_transfer_model, compile_transfer
from DL_cnn_custom import MacroF1

STAGE1_EPOCHS = 11   # median of 3.4 frozen stage-1 best_epochs [11, 14, 7]
STAGE2_EPOCHS = 8    # max of 3.4 unf=50 lr=1e-5 best_epochs [8, 1, 1]
                     # (median=1 loses fine-tune signal; max ensures fold-1
                     #  style training. Documented choice.)


def set_seeds(seed):
    import random
    random.seed(seed); np.random.seed(seed); tf.random.set_seed(seed)


def build_full_train_arrays():
    """Load + augment FULL train (245 -> 783). Final fit: no fold term."""
    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)
    X_tr_orig = np.stack([load_image(p, C.IMG_SIZE_TRANSFER)
                          for p in train["rel_path"]], axis=0)
    y_tr_orig = train["label"].to_numpy(np.int32) - 1
    counts = train["label"].value_counts().to_dict()
    plan = plan_augmentation(counts)
    X_parts = [X_tr_orig]; y_parts = [y_tr_orig]
    for cid in C.CLASS_IDS:
        idx = np.where(y_tr_orig == cid - 1)[0]
        if len(idx) == 0: continue
        n_add = max(0, plan[cid]["target"] - len(idx))
        if n_add == 0: continue
        rng = np.random.default_rng(C.SEED + 100000 + cid * 13)
        aug_imgs = np.empty((n_add, C.IMG_SIZE_TRANSFER,
                             C.IMG_SIZE_TRANSFER, 3), dtype=np.float32)
        for i in range(n_add):
            aug_imgs[i] = augment_image(X_tr_orig[idx[i % len(idx)]], rng)
        X_parts.append(aug_imgs)
        y_parts.append(np.full(n_add, cid - 1, dtype=np.int32))
    X_tr = np.concatenate(X_parts, axis=0)
    y_tr = np.concatenate(y_parts, axis=0)
    return X_tr, y_tr, len(train), len(X_tr)


def load_val_arrays():
    """Val (clip 5, unseen); diagnostic only."""
    m = load_manifest()
    val = m[m["role"] == "val"].reset_index(drop=True)
    X_val = np.stack([load_image(p, C.IMG_SIZE_TRANSFER)
                      for p in val["rel_path"]], axis=0)
    y_val = val["label"].to_numpy(np.int32) - 1
    return X_val, y_val


def main():
    print("== 3.5 FINAL TRANSFER LEARNING FIT + PERSIST ==")
    set_seeds(C.SEED)
    t_start = time.time()

    # Load winning config from 3.4
    bp_path = Path(C.DL_MODELS_DIR) / "best_params_transfer.json"
    bp = json.loads(bp_path.read_text())
    cfg = bp["config"]
    print(f"winning config: {cfg}")
    print(f"CV mean (3.4) : {bp['mean_macro_f1']:.4f} "
          f"std {bp['std_macro_f1']:.4f}")
    print(f"CV folds (3.4): {[round(x, 4) for x in bp['fold_macro_f1']]}")

    unf = int(cfg["unfreeze_last_n"])
    lr  = float(cfg["lr"])
    print(f"\nepochs: stage1={STAGE1_EPOCHS}, stage2={STAGE2_EPOCHS}")
    print(f"  stage1 = median of 3.4 frozen best_epochs [11, 14, 7]")
    print(f"  stage2 = max of 3.4 unf={unf} lr={lr:.0e} best_epochs "
          f"[8, 1, 1]")
    print(f"           (median=1 too few; max=8 ensures fold-1-style adapt)")

    # Full train
    X_tr, y_tr, n_orig, n_aug = build_full_train_arrays()
    print(f"\nfull train: {n_orig} orig -> {n_aug} aug")

    # ---------- Stage 1: frozen base ----------
    print(f"\n-- stage 1: frozen base, adam lr=1e-3, {STAGE1_EPOCHS} epochs --")
    set_seeds(C.SEED)
    m1 = build_transfer_model(unfreeze_last_n=0)
    compile_transfer(m1, lr=1e-3, optimizer="adam")
    t0 = time.time()
    h1 = m1.fit(X_tr, y_tr, batch_size=16,
                epochs=STAGE1_EPOCHS, verbose=0)
    print(f"  fit time: {time.time() - t0:.1f}s")

    # ---------- Stage 2: fine-tune ----------
    print(f"\n-- stage 2: unfreeze last {unf}, adam lr={lr:.0e}, "
          f"{STAGE2_EPOCHS} epochs --")
    set_seeds(C.SEED + 100 + unf)
    m2 = build_transfer_model(unfreeze_last_n=unf)
    m2.set_weights(m1.get_weights())
    compile_transfer(m2, lr=lr, optimizer="adam")
    t0 = time.time()
    h2 = m2.fit(X_tr, y_tr, batch_size=16,
                epochs=STAGE2_EPOCHS, verbose=0)
    print(f"  fit time: {time.time() - t0:.1f}s")

    # Train metrics (final model)
    y_tr_pred = m2.predict(X_tr, verbose=0).argmax(-1)
    train_acc = float(accuracy_score(y_tr, y_tr_pred))
    train_mf1 = float(f1_score(y_tr + 1, y_tr_pred + 1,
                               labels=list(range(1, 16)),
                               average="macro", zero_division=0))
    print(f"\ntrain accuracy (final): {train_acc:.4f}")
    print(f"train macro-F1 (final): {train_mf1:.4f}")

    # Reload check: capture proba BEFORE save
    X_5 = X_tr[:5]
    proba_before = m2.predict(X_5, verbose=0)

    # Persist model + preproc JSON
    model_path = Path(C.DL_MODELS_DIR) / "transfer_model.keras"
    m2.save(model_path)
    print(f"\nwrote {model_path} ({model_path.stat().st_size / 1024:.1f} KB)")

    preproc = {
        "model_path": str(model_path),
        "input_shape": [C.IMG_SIZE_TRANSFER, C.IMG_SIZE_TRANSFER, C.CHANNELS],
        "n_classes": C.N_CLASSES,
        "class_ids": list(C.CLASS_IDS),
        "preproc": "float32 /255 standard [0,1]; Rescaling(2,-1) is INSIDE the model",
        "config": cfg,
        "epochs_stage1": STAGE1_EPOCHS,
        "epochs_stage2": STAGE2_EPOCHS,
        "batch_size": 16,
        "n_train_orig": n_orig,
        "n_train_aug": n_aug,
    }
    preproc_path = Path(C.DL_MODELS_DIR) / "transfer_preproc.json"
    preproc_path.write_text(json.dumps(preproc, indent=2), encoding="utf-8")
    print(f"wrote {preproc_path}")

    # Reload check
    loaded = tf.keras.models.load_model(
        str(model_path), compile=False,
        custom_objects={"MacroF1": MacroF1}
    )
    proba_after = loaded.predict(X_5, verbose=0)
    delta = float(np.max(np.abs(proba_before - proba_after)))
    print(f"reload max|delta| (5 rows): {delta:.3e}")
    assert delta < 1e-6, f"reload delta {delta} >= 1e-6"

    # Val diagnostic (clip 5, unseen) — NOT used for training/selection
    X_val, y_val = load_val_arrays()
    y_val_pred = loaded.predict(X_val, verbose=0).argmax(-1)
    val_acc = float(accuracy_score(y_val, y_val_pred))
    val_mf1 = float(f1_score(y_val + 1, y_val_pred + 1,
                             labels=list(range(1, 16)),
                             average="macro", zero_division=0))
    print(f"\nval (clip 5) accuracy : {val_acc:.4f}")
    print(f"val (clip 5) macro-F1 : {val_mf1:.4f}")
    print("  (diagnostic only; NOT used for training or selection)")

    print(f"\ntotal wall time: {time.time() - t_start:.1f}s")
    print("\nPASS")


if __name__ == "__main__":
    main()