"""5.1 - DL predict wrapper (selected DL model, FR4 reject via ML mask)."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import pandas as pd
import tensorflow as tf
import cv2

from DL_data import load_image, load_manifest
from DL_cnn_custom import MacroF1

# ---- FR4 reject: import ML mask utilities ----
# Try mask.py first (ML pipeline), then features.py fallback.
_FR4_AVAILABLE = False
_mask_is_usable = None
_extract_mask = None
try:
    from mask import mask_is_usable as _mask_is_usable
    try:
        from mask import extract_mask as _extract_mask
    except ImportError:
        _extract_mask = None
    _FR4_AVAILABLE = True
except ImportError:
    try:
        from features import mask_is_usable as _mask_is_usable
        _FR4_AVAILABLE = True
    except ImportError:
        pass

# ---- Load selected model once ----
_SEL = json.loads(
    (Path(C.DL_MODELS_DIR) / "selected_dl_model.json").read_text())
_PREPROC = json.loads(Path(_SEL["preproc_path"]).read_text())
_INPUT_SIZE = int(_PREPROC["input_shape"][0])
_MODEL = tf.keras.models.load_model(
    str(_SEL["model_path"]), compile=False,
    custom_objects={"MacroF1": MacroF1})
_MODEL_NAME = _SEL["selected"]


def preprocess_crop(path):
    """Load crop PNG, resize to _INPUT_SIZE, /255 standard. Float32 [0,1]."""
    return load_image(path, _INPUT_SIZE)


def _check_fr4(img_bgr):
    """Return True if mask usable (FR4 pass), False to reject.
    Uses ML mask_is_usable via extract_mask or direct call.
    Falls back to True (no reject) if mask utilities unavailable or error.
    """
    if not _FR4_AVAILABLE:
        return True
    try:
        if _extract_mask is not None:
            mask = _extract_mask(img_bgr)
            return bool(_mask_is_usable(mask))
        return bool(_mask_is_usable(img_bgr))
    except TypeError:
        # fallback: try direct call if extract_mask path failed
        try:
            return bool(_mask_is_usable(img_bgr))
        except Exception as e:
            print(f"WARN FR4 check failed: {e}")
            return True
    except Exception as e:
        print(f"WARN FR4 check failed: {e}")
        return True


def predict_crop(path):
    """Predict one crop.

    Returns: (label, proba, status)
      label  : 1..15 (ok) or -1 (rejected)
      proba  : np.ndarray shape (15,) or None
      status : 'ok' | 'mask_unusable' | 'load_error'
    """
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        return -1, None, "load_error"

    if not _check_fr4(img):
        return -1, None, "mask_unusable"

    x = preprocess_crop(path)
    proba = _MODEL.predict(x[None, ...], verbose=0)[0]
    label = int(proba.argmax()) + 1
    return label, proba, "ok"


# [5.1] batch_predict: original single-folder batch predictor.
# Commented out for [DEMO-5.1] augmentation (recursive mode + richer columns).
# def batch_predict(folder, out_csv):
#     """Predict all PNGs in folder, write CSV. Returns DataFrame."""
#     folder = Path(folder)
#     files = sorted(folder.glob("*.png"))
#     rows = []
#     for f in files:
#         label, proba, status = predict_crop(f)
#         row = {
#             "filename": f.name,
#             "label": label,
#             "status": status,
#             "confidence": float(proba.max()) if proba is not None else None,
#             "proba_sum": float(proba.sum()) if proba is not None else None,
#         }
#         rows.append(row)
#     df = pd.DataFrame(rows)
#     df.to_csv(out_csv, index=False)
#     return df

# [DEMO-5.1] batch_predict: recursive mode + class_folder / true_class /
# role / correct / proba_1..15 columns for self-documenting demo CSV.
# role is joined from DL_manifest.csv by filename so per-role accuracy
# (train / val / test) can be shown in the demo.
def _infer_true_class(p):
    """Return int 1..15 if parent folder name is a class digit, else None."""
    try:
        v = int(Path(p).parent.name)
        return v if 1 <= v <= 15 else None
    except (ValueError, AttributeError, TypeError):
        return None


def batch_predict(folder, out_csv, recursive=False):
    """Predict all PNGs under folder, write CSV. Returns DataFrame."""
    folder = Path(folder)
    pattern = "**/*.png" if recursive else "*.png"
    files = sorted(folder.glob(pattern))
# [6.2-fix] role_lookup: manifest filename has class prefix ("1/clip1_...")
# — key by basename so f.name (clip1_...) resolves.
    m = load_manifest()
    role_lookup = {Path(fn).name: role
                   for fn, role in zip(m["filename"], m["role"])}
    rows = []
    for f in files:
        label, proba, status = predict_crop(f)
        true_c = _infer_true_class(f)
        row = {
            "filename": f.name,
            "class_folder": f.parent.name,
            "true_class": true_c if true_c is not None else -1,
            "role": role_lookup.get(f.name, "unknown"),
            "status": status,
            "predicted_label": label if label is not None else -1,
            "correct": (true_c == label)
                       if (true_c is not None and label is not None) else None,
            "confidence": float(proba.max()) if proba is not None else None,
            "proba_sum": float(proba.sum()) if proba is not None else None,
        }
        if proba is not None:
            for i in range(proba.shape[0]):
                row[f"proba_{i+1}"] = round(float(proba[i]), 6)
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(out_csv, index=False)
    return df


if __name__ == "__main__":
    print("== 5.1 DL PREDICT WRAPPER ==")
    print(f"selected model: {_MODEL_NAME}")
    print(f"input_size    : {_INPUT_SIZE}")
    print(f"FR4 check     : {'ENABLED' if _FR4_AVAILABLE else 'DISABLED'}")
    print(f"model size    : "
          f"{Path(_SEL['model_path']).stat().st_size / 1024:.1f} KB")

# [DEMO-5.1] batch CLI mode: pass a folder path as argv[1]. Auto-detects
# recursive (all 15 class folders) vs single folder. Smoke-test block
# below stays unchanged for no-arg runs.
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
        if not target.exists():
            print(f"ERROR: target not found: {target}")
            sys.exit(1)
        subdirs = {d.name for d in target.iterdir() if d.is_dir()} \
                  if target.is_dir() else set()
        recursive = all(str(i) in subdirs for i in range(1, 16))
        mode = ("recursive (all 15 class folders)" if recursive
                else "single folder")
        print(f"\nmode    : {mode}")
        print(f"target  : {target}")
        out = Path(C.DL_LOGS_DIR) / "5.1-batch_output_dl.csv"
        df = batch_predict(target, out, recursive=recursive)
        n_ok = int((df["status"] == "ok").sum())
        n_rej = len(df) - n_ok
        print(f"processed: {len(df)} crops  |  ok: {n_ok}  |  rejected: {n_rej}")
        if n_rej:
            for s, c in df[df["status"] != "ok"]["status"].value_counts().items():
                print(f"  reject[{s}] = {c}")
        if recursive and "correct" in df.columns:
            df_ok = df[df["status"] == "ok"].copy()
            per_class = df_ok.groupby("class_folder").agg(
                n=("filename", "count"),
                correct=("correct", lambda s: s.eq(True).sum()),
            )
            per_class["acc"] = (per_class["correct"] / per_class["n"]).round(3)
            print("\nper-class accuracy:")
            print(per_class.to_string())
            per_role = df_ok.groupby("role").agg(
                n=("filename", "count"),
                correct=("correct", lambda s: s.eq(True).sum()),
            )
            per_role["acc"] = (per_role["correct"] / per_role["n"]).round(4)
            print("\nper-role accuracy:")
            print(per_role.to_string())
        print(f"wrote   : {out}")
        print("\nPASS")
        sys.exit(0)

    # Smoke: one val crop
    m = load_manifest()
    val_df = m[m["role"] == "val"].reset_index(drop=True)
    sample = val_df.iloc[0]
    print(f"\nsmoke test crop: {sample['filename']}")
    print(f"true label     : {sample['label']}")

    label, proba, status = predict_crop(sample["rel_path"])
    print(f"pred label     : {label}")
    print(f"status         : {status}")

    if proba is not None:
        assert proba.shape == (15,), f"expected (15,), got {proba.shape}"
        assert abs(proba.sum() - 1.0) < 1e-3, \
            f"proba sum not ~1: {proba.sum()}"
        print(f"proba shape    : {proba.shape}")
        print(f"proba sum      : {proba.sum():.4f}")
        top3 = proba.argsort()[-3:][::-1]
        top3_str = ", ".join(
            f"C{int(i)+1}:{proba[i]:.4f}" for i in top3)
        print(f"top-3 proba    : {top3_str}")
        print(f"correct        : {label == int(sample['label'])}")
    else:
        print("NOTE: proba None (FR4 rejected or load error)")

    print("\nPASS")