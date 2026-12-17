"""4.1 - Model selection: custom CNN vs transfer."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf
from sklearn.metrics import f1_score, accuracy_score

from DL_data import load_manifest, load_image
from DL_cnn_custom import MacroF1


def load_models():
    custom_path = Path(C.DL_MODELS_DIR) / "custom_cnn.keras"
    transfer_path = Path(C.DL_MODELS_DIR) / "transfer_model.keras"
    custom = tf.keras.models.load_model(
        str(custom_path), compile=False,
        custom_objects={"MacroF1": MacroF1})
    transfer = tf.keras.models.load_model(
        str(transfer_path), compile=False,
        custom_objects={"MacroF1": MacroF1})
    return custom, transfer


def time_per_crop(model, X, warmup=3):
    """Median/p95 per-crop predict latency (ms). Uses predict() with
    batch=1, matching deployment path (5.1)."""
    for i in range(warmup):
        _ = model.predict(X[i:i+1], verbose=0)
    times = []
    for i in range(len(X)):
        t0 = time.perf_counter()
        _ = model.predict(X[i:i+1], verbose=0)
        times.append((time.perf_counter() - t0) * 1000)
    arr = np.array(times)
    return float(np.median(arr)), float(np.percentile(arr, 95))


def main():
    print("== 4.1 MODEL SELECTION: CUSTOM CNN vs TRANSFER ==")
    t_start = time.time()

    # ---- CV evidence ----
    custom_search = json.loads(
        (Path(C.DL_LOGS_DIR) / "2.3_custom_search.json").read_text())
    transfer_search = json.loads(
        (Path(C.DL_LOGS_DIR) / "3.4_transfer_search.json").read_text())
    c_best = custom_search["best"]
    t_best = transfer_search["best"]

    c_cv_mean = float(c_best["mean_macro_f1"])
    c_cv_std = float(c_best["std_macro_f1"])
    t_cv_mean = float(t_best["mean"])
    t_cv_std = float(t_best["std"])

    print("\n-- CV evidence (from 2.3 / 3.4, HP-selected best configs) --")
    print(f"custom CNN : mean={c_cv_mean:.4f}  std={c_cv_std:.4f}  "
          f"folds={[round(x,4) for x in c_best['fold_macro_f1']]}")
    print(f"transfer   : mean={t_cv_mean:.4f}  std={t_cv_std:.4f}  "
          f"folds={[round(x,4) for x in t_best['folds']]}")

    # ---- Configs + sizes ----
    c_pre = json.loads(
        (Path(C.DL_MODELS_DIR) / "custom_cnn_preproc.json").read_text())
    t_pre = json.loads(
        (Path(C.DL_MODELS_DIR) / "transfer_preproc.json").read_text())
    c_size_kb = (Path(C.DL_MODELS_DIR) / "custom_cnn.keras").stat().st_size / 1024
    t_size_kb = (Path(C.DL_MODELS_DIR) / "transfer_model.keras").stat().st_size / 1024
    print(f"\ncustom config  : {c_pre['config']}")
    print(f"transfer config: {t_pre['config']}")
    print(f"custom size    : {c_size_kb:.1f} KB ({c_size_kb/1024:.2f} MB)")
    print(f"transfer size  : {t_size_kb:.1f} KB ({t_size_kb/1024:.2f} MB)")

    # ---- Load models ----
    print("\nloading models...")
    custom, transfer = load_models()

    # ---- Val arrays ----
    manifest = load_manifest()
    val_df = manifest[manifest["role"] == "val"].reset_index(drop=True)
    y_val = val_df["label"].to_numpy(np.int32) - 1
    print(f"val crops: {len(val_df)}")

    X_val_c = np.stack([load_image(p, C.IMG_SIZE_CUSTOM)
                        for p in val_df["rel_path"]], axis=0)
    X_val_t = np.stack([load_image(p, C.IMG_SIZE_TRANSFER)
                        for p in val_df["rel_path"]], axis=0)

    # ---- Val diagnostics (recompute; should match 2.4 / 3.5) ----
    c_pred = custom.predict(X_val_c, verbose=0).argmax(-1)
    c_val_mf1 = float(f1_score(y_val+1, c_pred+1,
                              labels=list(range(1, 16)),
                              average="macro", zero_division=0))
    c_val_acc = float(accuracy_score(y_val, c_pred))
    t_pred = transfer.predict(X_val_t, verbose=0).argmax(-1)
    t_val_mf1 = float(f1_score(y_val+1, t_pred+1,
                              labels=list(range(1, 16)),
                              average="macro", zero_division=0))
    t_val_acc = float(accuracy_score(y_val, t_pred))

    print(f"\n-- val (clip 5) diagnostic --")
    print(f"custom CNN : macro-F1={c_val_mf1:.4f}  acc={c_val_acc:.4f}")
    print(f"transfer   : macro-F1={t_val_mf1:.4f}  acc={t_val_acc:.4f}")

    # ---- Inference timing ----
    print("\n-- per-crop inference timing (predict batch=1, full val 128 crops) --")
    c_med, c_p95 = time_per_crop(custom, X_val_c, warmup=3)
    print(f"custom CNN : median={c_med:.2f} ms  p95={c_p95:.2f} ms")
    t_med, t_p95 = time_per_crop(transfer, X_val_t, warmup=3)
    print(f"transfer   : median={t_med:.2f} ms  p95={t_p95:.2f} ms")

    # ---- Comparison table ----
    print("\n=== COMPARISON TABLE ===")
    print(f"{'metric':<24} {'custom CNN':>16} {'transfer':>16}")
    print("-" * 60)
    rows = [
        ("CV mean macro-F1", f"{c_cv_mean:.4f}", f"{t_cv_mean:.4f}"),
        ("CV std macro-F1", f"{c_cv_std:.4f}", f"{t_cv_std:.4f}"),
        ("val clip5 macro-F1", f"{c_val_mf1:.4f}", f"{t_val_mf1:.4f}"),
        ("val clip5 acc", f"{c_val_acc:.4f}", f"{t_val_acc:.4f}"),
        ("model size MB", f"{c_size_kb/1024:.2f}", f"{t_size_kb/1024:.2f}"),
        ("inference median ms", f"{c_med:.2f}", f"{t_med:.2f}"),
        ("inference p95 ms", f"{c_p95:.2f}", f"{t_p95:.2f}"),
        ("input size", str(c_pre['input_shape'][0]), str(t_pre['input_shape'][0])),
    ]
    for label, cval, tval in rows:
        print(f"{label:<24} {cval:>16} {tval:>16}")

    # ---- Selection ----
    print("\n=== SELECTION ===")
    print("rule: higher CV mean macro-F1; tie-break smaller size / faster inference")
    print(f"  custom CV mean   : {c_cv_mean:.4f}")
    print(f"  transfer CV mean : {t_cv_mean:.4f}")
    diff = t_cv_mean - c_cv_mean
    print(f"  difference       : {diff:+.4f}")

    if abs(diff) > 0.01:
        if diff > 0:
            selected = "transfer"
            reason = (f"transfer CV mean {t_cv_mean:.4f} > custom "
                      f"{c_cv_mean:.4f} (+{diff:.4f})")
        else:
            selected = "custom"
            reason = (f"custom CV mean {c_cv_mean:.4f} > transfer "
                      f"{t_cv_mean:.4f} (+{-diff:.4f})")
    else:
        if c_size_kb <= t_size_kb:
            selected = "custom"
            reason = (f"CV means within 0.01; custom smaller "
                      f"({c_size_kb/1024:.2f} MB vs {t_size_kb/1024:.2f} MB)")
        else:
            selected = "transfer"
            reason = (f"CV means within 0.01; transfer smaller "
                      f"({t_size_kb/1024:.2f} MB vs {c_size_kb/1024:.2f} MB)")

    print(f"\nSELECTED: {selected}")
    print(f"REASON  : {reason}")

    # ---- Write selection JSON ----
    if selected == "transfer":
        sel = {
            "selected": "transfer",
            "reason": reason,
            "model_path": str(Path(C.DL_MODELS_DIR) / "transfer_model.keras"),
            "preproc_path": str(Path(C.DL_MODELS_DIR) / "transfer_preproc.json"),
            "cv_mean_macro_f1": t_cv_mean,
            "cv_std_macro_f1": t_cv_std,
            "val_clip5_macro_f1": t_val_mf1,
            "inference_median_ms": t_med,
            "inference_p95_ms": t_p95,
            "model_size_mb": t_size_kb / 1024,
            "input_size": t_pre["input_shape"][0],
        }
    else:
        sel = {
            "selected": "custom",
            "reason": reason,
            "model_path": str(Path(C.DL_MODELS_DIR) / "custom_cnn.keras"),
            "preproc_path": str(Path(C.DL_MODELS_DIR) / "custom_cnn_preproc.json"),
            "cv_mean_macro_f1": c_cv_mean,
            "cv_std_macro_f1": c_cv_std,
            "val_clip5_macro_f1": c_val_mf1,
            "inference_median_ms": c_med,
            "inference_p95_ms": c_p95,
            "model_size_mb": c_size_kb / 1024,
            "input_size": c_pre["input_shape"][0],
        }

    sel["comparison"] = {
        "custom": {
            "cv_mean": c_cv_mean, "cv_std": c_cv_std,
            "val_macro_f1": c_val_mf1, "val_acc": c_val_acc,
            "inference_median_ms": c_med, "inference_p95_ms": c_p95,
            "model_size_mb": c_size_kb / 1024,
            "input_size": c_pre["input_shape"][0],
            "config": c_pre["config"],
        },
        "transfer": {
            "cv_mean": t_cv_mean, "cv_std": t_cv_std,
            "val_macro_f1": t_val_mf1, "val_acc": t_val_acc,
            "inference_median_ms": t_med, "inference_p95_ms": t_p95,
            "model_size_mb": t_size_kb / 1024,
            "input_size": t_pre["input_shape"][0],
            "config": t_pre["config"],
        },
    }
    out = Path(C.DL_MODELS_DIR) / "selected_dl_model.json"
    out.write_text(json.dumps(sel, indent=2), encoding="utf-8")
    print(f"\nwrote {out}")

    print(f"\ntotal wall time: {time.time() - t_start:.1f}s")
    print("\nPASS")


if __name__ == "__main__":
    main()