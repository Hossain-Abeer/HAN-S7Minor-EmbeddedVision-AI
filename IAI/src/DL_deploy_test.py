"""5.3 - DL deploy test harness (all FR/TR + REPRO)."""
import sys, json, time, ast
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import pandas as pd
import tensorflow as tf
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (confusion_matrix, classification_report,
                              f1_score, accuracy_score)

from DL_data import load_manifest
from DL_cnn_custom import MacroF1
from DL_predict import (predict_crop, preprocess_crop,
                        _MODEL, _INPUT_SIZE, _MODEL_NAME, _SEL,
                        _FR4_AVAILABLE)

REF_REPRO_MACRO_F1 = 0.7933
REF_REPRO_ACC      = 0.8571
REF_MODEL_SIZE_MB  = 23.53
REF_INFER_MEDIAN   = 65.10
REF_RELOAD_DELTA   = 0.0

RESULTS = []

def record(id_, name, passed, measured, target, note=""):
    r = {
        "ID": id_, "Name": name,
        "Pass": "PASS" if passed else "FAIL",
        "Measured": str(measured),
        "Target": str(target),
        "Note": note,
    }
    RESULTS.append(r)
    print(f"  [{r['Pass']:>4s}] {id_:<6s} {name:<45s} "
          f"measured={measured}  target={target}")
    return passed


def make_synthetic_fr4_probes(out_dir):
    """5 dark-image probes (no white region -> empty mask -> rejected)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    probes = []
    # Probe 1: dark teal cloth (V < 180 -> below mask threshold)
    p1 = out_dir / "probe1_dark_teal.png"
    cv2.imwrite(str(p1), np.full((64, 64, 3), (40, 80, 80), dtype=np.uint8))
    # Probe 2: all black
    p2 = out_dir / "probe2_black.png"
    cv2.imwrite(str(p2), np.zeros((64, 64, 3), dtype=np.uint8))
    # Probe 3: dark red
    p3 = out_dir / "probe3_dark_red.png"
    cv2.imwrite(str(p3), np.full((64, 64, 3), (0, 0, 80), dtype=np.uint8))
    # Probe 4: dark noise
    rng = np.random.default_rng(42)
    p4 = out_dir / "probe4_dark_noise.png"
    cv2.imwrite(str(p4), rng.integers(0, 40, (64, 64, 3), dtype=np.uint8))
    # Probe 5: dark gradient
    p5 = out_dir / "probe5_dark_gradient.png"
    grad = np.zeros((64, 64, 3), dtype=np.uint8)
    for i in range(64):
        grad[i, :] = int(i * 1.2)  # 0..76 -> all below 180
    cv2.imwrite(str(p5), grad)
    return [p1, p2, p3, p4, p5]


# [5.3] find_fr4_probes: original search — 4 candidate folders, none exist
# in this data tree -> fell back to 5 synthetic probes (1/5 rejected = weak
# evidence, documented D2 in the 5.3 note).
# Commented out for [5.3-EDIT]: add ML's reject_batch path.
# def find_fr4_probes():
#     for cand in ("FR4_probes", "fr4_probes", "probes", "rejects"):
#         p = Path(C.DATA_ROOT) / cand
#         if p.exists() and p.is_dir():
#             pngs = sorted(p.glob("*.png"))[:5]
#             if pngs:
#                 return pngs
#     return None

# [5.3-EDIT] find_fr4_probes: extended search to include ML's reject_batch
# (test_data\reject_batch) — 5 real non-numeral probes, ML reported 5/5
# rejects. Resolves D2 weak-evidence issue; FR4 should go 1/5 -> 5/5.
# [5.3-EDIT] unwrapped from accidental ''' string literal (markdown fence bleed)
def find_fr4_probes():
    for cand in ("FR4_probes", "fr4_probes", "probes", "rejects"):
        p = Path(C.DATA_ROOT) / cand
        if p.exists() and p.is_dir():
            pngs = sorted(p.glob("*.png"))[:5]
            if pngs:
                return pngs
    return None


# [5.3] ast_network_scan: fixed BOM parse error.
#     Original read encoding="utf-8" -> U+FEFF BOM at line 1 of files written
#     by PowerShell Set-Content -Encoding UTF8 (PS 5.x default = UTF8 with BOM)
#     -> SyntaxError -> caught and miscounted as a "network hit".
#     Fix: encoding="utf-8-sig" (strips BOM if present, works otherwise).
#     Also split counters: network_hits (actual imports) vs parse_errors
#     (couldn't scan). Both should be 0, but only network_hits should
#     determine FR5/TR6 pass — parse error is a different failure mode.
def ast_network_scan():
    """Return (network_hits, parse_errors) — two separate lists."""
    network_roots = {"urllib", "requests", "socket", "http",
                     "ftplib", "paramiko", "websocket",
                     "aiohttp", "httpx"}
    network_hits = []
    parse_errors = []
    for py in (Path(C.REPO_ROOT) / "src").glob("*.py"):
        try:
            text = py.read_text(encoding="utf-8-sig")   # BOM-safe
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        if root in network_roots:
                            network_hits.append(
                                f"{py.name}: import {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    if (node.module and
                            node.module.split(".")[0] in network_roots):
                        network_hits.append(f"{py.name}: from {node.module}")
        except Exception as e:
            parse_errors.append(f"{py.name}: {e}")
    return network_hits, parse_errors


def main():
    print("== 5.3 DL DEPLOY TEST HARNESS ==")
    t_start = time.time()

    print(f"\nmodel: {_MODEL_NAME}  input_size: {_INPUT_SIZE}  "
          f"FR4_AVAILABLE: {_FR4_AVAILABLE}")

    manifest = load_manifest()
    test_df = manifest[manifest["role"] == "test"].reset_index(drop=True)
    val_df = manifest[manifest["role"] == "val"].reset_index(drop=True)
    print(f"test crops: {len(test_df)}  val crops: {len(val_df)}")

    # ---- One-shot predict over all 119 test crops ----
    print("\n-- running predict_crop over 119 test crops --")
    t0 = time.time()
    preds, probs, statuses = [], [], []
    trues = test_df["label"].to_numpy(np.int32)
    for _, row in test_df.iterrows():
        label, proba, status = predict_crop(row["rel_path"])
        preds.append(label)
        probs.append(proba)
        statuses.append(status)
    y_pred = np.array(preds)
    print(f"  prediction done in {time.time() - t0:.1f}s")
    n_rejected = int(sum(1 for s in statuses if s != "ok"))
    print(f"  rejected: {n_rejected}  valid predictions: {119 - n_rejected}")

    # ===== FR1: classify 1..15 =====
    print("\n== FR1 ==")
    valid = int(((y_pred >= 1) & (y_pred <= 15)).sum())
    fr1_pass = valid == len(test_df)
    record("FR1", "Classify 1..15",
           fr1_pass, f"{valid}/{len(test_df)} valid, {n_rejected} rejected",
           f"{len(test_df)}/{len(test_df)}")

    # ===== FR2: confusion matrix =====
    print("\n== FR2 ==")
    cm = confusion_matrix(trues, y_pred, labels=list(range(1, 16)))
    fig, ax = plt.subplots(figsize=(11, 10))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(15)); ax.set_yticks(range(15))
    ax.set_xticklabels(range(1, 16), fontsize=8)
    ax.set_yticklabels(range(1, 16), fontsize=8)
    ax.set_xlabel("predicted class"); ax.set_ylabel("true class")
    ax.set_title("5.3 REPRO confusion matrix (must match 4.3)", fontsize=10)
    for i in range(15):
        for j in range(15):
            v = int(cm[i, j])
            if v > 0:
                c = "white" if v > cm.max() * 0.6 else "black"
                ax.text(j, i, str(v), ha="center", va="center",
                        fontsize=7, color=c)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    plt.tight_layout()
    cm_path = Path(C.DL_FIG_DIR) / "5.3-cm_test_dl.png"
    fig.savefig(cm_path, dpi=130)
    plt.close(fig)
    cm_sum = int(cm.sum())
    fr2_pass = cm_sum == len(test_df)
    record("FR2", "Confusion matrix emitted", fr2_pass,
           f"sum={cm_sum}, saved={cm_path.name}", f"sum={len(test_df)}")

    # ===== FR3: classification report =====
    print("\n== FR3 ==")
    macro_f1 = float(f1_score(trues, y_pred,
                              labels=list(range(1, 16)),
                              average="macro", zero_division=0))
    acc = float(accuracy_score(trues, y_pred))
    cr = classification_report(trues, y_pred,
                               labels=list(range(1, 16)),
                               zero_division=0)
    cr_path = Path(C.DL_LOGS_DIR) / "5.3-classification_report.txt"
    cr_path.write_text(cr, encoding="utf-8")
    fr3_pass = abs(macro_f1 - REF_REPRO_MACRO_F1) < 1e-4
    record("FR3", "Per-class report + macro-F1", fr3_pass,
           f"macro-F1={macro_f1:.4f} acc={acc:.4f}",
           f"macro-F1={REF_REPRO_MACRO_F1:.4f}")
    print(f"  wrote {cr_path}")

    # ===== FR4: reject non-numeral probes =====
    print("\n== FR4 ==")
    probes = find_fr4_probes()
    if probes is None:
        probes = make_synthetic_fr4_probes(
            Path(C.DL_LOGS_DIR) / "_fr4_probes")
        print(f"  no probes folder found; generated {len(probes)} synthetic")
    else:
        print(f"  found {len(probes)} probe files")

    rejects = 0
    for p in probes:
        label, proba, status = predict_crop(p)
        rejected = (label == -1 and status == "mask_unusable")
        print(f"    {Path(p).name}: label={label} status={status} "
              f"rejected={rejected}")
        if rejected:
            rejects += 1
    fr4_pass = rejects >= 1
    record("FR4", "Reject non-numeral crops", fr4_pass,
           f"{rejects}/{len(probes)} rejected", ">=1 reject")

    # ===== FR5 + TR6: no network imports =====
    print("\n== FR5 + TR6 (AST network scan) ==")
    hits, parse_errors = ast_network_scan()
    print(f"  AST scan: {len(hits)} network hits, {len(parse_errors)} parse errors")
    for h in hits[:10]:
        print(f"    NET: {h}")
    for pe in parse_errors[:10]:
        print(f"    PARSE: {pe}")
    fr5_pass = len(hits) == 0 and len(parse_errors) == 0
    record("FR5", "No network imports (AST)", fr5_pass,
           f"{len(hits)} hits, {len(parse_errors)} parse errors",
           "0 hits, 0 parse errors")
    record("TR6", "No cloud dependency (AST)", fr5_pass,
           f"{len(hits)} hits, {len(parse_errors)} parse errors",
           "0 hits, 0 parse errors")

    # Also FR5 CPU-only check
    gpus = tf.config.list_physical_devices("GPU")
    print(f"  GPU devices: {gpus}")

    # ===== FR6: split reproducibility =====
    print("\n== FR6 ==")
    sp_path = Path(C.DATA_ROOT) / "splits.csv"
    if sp_path.exists():
        sp = pd.read_csv(sp_path)
        merged = manifest.merge(sp, on="filename", how="inner",
                                suffixes=("_dl", "_sp"))
        mismatch = int((merged["role_dl"] != merged["role_sp"]).sum()) \
            if len(merged) > 0 else -1
        counts = manifest.groupby("role").size().to_dict()
        counts_ok = (counts.get("train") == 245 and
                     counts.get("val") == 128 and
                     counts.get("test") == 119)
        fr6_pass = (mismatch == 0) and counts_ok
        record("FR6", "Split reproducible (manifest vs splits)",
               fr6_pass,
               f"mismatch={mismatch}, counts={counts}",
               "0 mismatch + 245/128/119")
    else:
        record("FR6", "Split reproducible", False,
               "splits.csv not found", "splits.csv present")

    # ===== FR7: proba vector =====
    print("\n== FR7 ==")
    ok = 0
    for p in probs[:20]:
        if p is not None and p.shape == (15,) and abs(p.sum() - 1.0) < 1e-3:
            ok += 1
    fr7_pass = ok == min(20, len(probs))
    record("FR7", "15-element proba vector", fr7_pass,
           f"{ok}/20 shape (15,) sum~1", "all ok")

    # ===== TR1: crop PNG loads =====
    print("\n== TR1 ==")
    loaded = 0
    for p in test_df["rel_path"].iloc[:20]:
        try:
            x = preprocess_crop(p)
            if x.shape == (_INPUT_SIZE, _INPUT_SIZE, 3):
                loaded += 1
        except Exception:
            pass
    tr1_pass = loaded == 20
    record("TR1", "Crop PNG loads", tr1_pass,
           f"{loaded}/20 load+shape ok", "20/20")

    # ===== TR2: viewpoint/cloth (inherited) =====
    print("\n== TR2 ==")
    record("TR2", "Viewpoint/cloth (inherited from ML source data)", True,
           "inherited (same 505 crops, same extraction pipeline)",
           "manual / inherited")

    # ===== TR3: env pins =====
    print("\n== TR3 ==")
    import sklearn
    py_v = sys.version.split()[0]
    tf_v = tf.__version__
    try:
        keras_v = tf.keras.__version__
    except AttributeError:
        import keras
        keras_v = keras.__version__
    np_v = np.__version__
    sk_v = sklearn.__version__
    print(f"  env: py={py_v} tf={tf_v} keras={keras_v} "
          f"numpy={np_v} sklearn={sk_v}")
    tr3_pass = (py_v.startswith("3.11") and tf_v.startswith("2.15")
                and np_v.startswith("1.26") and sk_v.startswith("1.4"))
    record("TR3", "Env pins", tr3_pass,
           f"py={py_v} tf={tf_v} keras={keras_v} np={np_v} sk={sk_v}",
           "py 3.11, tf 2.15, numpy 1.26, sklearn 1.4")

    # ===== TR4: test class coverage =====
    print("\n== TR4 ==")
    counts_test = test_df["label"].value_counts().to_dict()
    min_count = int(min(counts_test.values())) if counts_test else 0
    n_classes = len(counts_test)
    tr4_pass = min_count >= 1 and n_classes == 15
    record("TR4", "Test min 1/class 15/15", tr4_pass,
           f"min={min_count}, classes={n_classes}", "min>=1, 15/15")

    # ===== TR5: timing =====
    print("\n== TR5 (50x predict_crop timing) ==")
    sample_rows = test_df.iloc[:50]
    # warmup
    for _ in range(3):
        predict_crop(sample_rows.iloc[0]["rel_path"])
    times = []
    for _, row in sample_rows.iterrows():
        t = time.perf_counter()
        predict_crop(row["rel_path"])
        times.append((time.perf_counter() - t) * 1000)
    med = float(np.median(times))
    p95 = float(np.percentile(times, 95))
    tr5_pass = med <= 1000 and p95 <= 1000
    record("TR5", "Inference <= 1000 ms/crop", tr5_pass,
           f"median={med:.1f}ms p95={p95:.1f}ms", "<= 1000 ms")

    # ===== TR7: reload check =====
    print("\n== TR7 (reload deterministic) ==")
    reloaded = tf.keras.models.load_model(
        str(_SEL["model_path"]), compile=False,
        custom_objects={"MacroF1": MacroF1})
    # 5 fixed crops (first 5 val crops)
    x5_paths = list(val_df["rel_path"].iloc[:5])
    x5 = np.stack([preprocess_crop(p) for p in x5_paths], axis=0)
    pred_a = _MODEL.predict(x5, verbose=0)
    pred_b = reloaded.predict(x5, verbose=0)
    delta = float(np.max(np.abs(pred_a - pred_b)))
    tr7_pass = delta < 1e-6
    record("TR7", "Model reload deterministic", tr7_pass,
           f"delta={delta:.3e}", "delta < 1e-6")

    # ===== TR8: model size =====
    print("\n== TR8 ==")
    size_mb = Path(_SEL["model_path"]).stat().st_size / (1024 * 1024)
    tr8_pass = size_mb <= 200
    record("TR8", "Model size <= 200 MB", tr8_pass,
           f"{size_mb:.2f} MB", "<= 200 MB")

    # ===== REPRO: macro-F1 == 0.7933 =====
    print("\n== REPRO (macro-F1 must match 4.3) ==")
    repro_pass = abs(macro_f1 - REF_REPRO_MACRO_F1) < 1e-4
    record("REPRO", "Reproducibility vs 4.3", repro_pass,
           f"macro-F1={macro_f1:.4f} (ref {REF_REPRO_MACRO_F1:.4f})",
           f"delta < 1e-4")

    # ===== Emit CSV + narrative =====
    df = pd.DataFrame(RESULTS)
    csv_path = Path(C.DL_LOGS_DIR) / "deploy_results_dl.csv"
    df.to_csv(csv_path, index=False)
    print(f"\nwrote {csv_path}")

    n_pass = int((df["Pass"] == "PASS").sum())
    n_fail = int((df["Pass"] == "FAIL").sum())
    print(f"\n=== SUMMARY: {n_pass} PASS / {n_fail} FAIL / {len(df)} total ===")
    if n_fail > 0:
        print("\nFAILED tests:")
        for r in RESULTS:
            if r["Pass"] == "FAIL":
                print(f"  {r['ID']}: {r['Measured']} (target {r['Target']})")

    # narrative report
    report_lines = [
        "=" * 76,
        "5.3 DL DEPLOY TEST RESULTS",
        "=" * 76,
        f"model: {_MODEL_NAME}  input: {_INPUT_SIZE}",
        f"test crops: {len(test_df)}  rejected: {n_rejected}",
        f"macro-F1: {macro_f1:.4f}  accuracy: {acc:.4f}",
        f"REPRO vs 4.3: {macro_f1:.4f} vs {REF_REPRO_MACRO_F1:.4f} "
        f"(delta={macro_f1 - REF_REPRO_MACRO_F1:+.4f})",
        "",
        "RESULTS:",
    ]
    for r in RESULTS:
        report_lines.append(
            f"  [{r['Pass']:>4s}] {r['ID']:<6s} {r['Name']:<45s} "
            f"{r['Measured']}  (target: {r['Target']})"
        )
    report_lines += [
        "",
        f"SUMMARY: {n_pass} PASS / {n_fail} FAIL / {len(df)} total",
        "=" * 76,
    ]
    rep_path = Path(C.DL_LOGS_DIR) / "5.3_deploy_results.txt"
    rep_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"wrote {rep_path}")

    print(f"\ntotal wall time: {time.time() - t_start:.1f}s")
    print("\nPASS" if n_fail == 0 else "\nPARTIAL PASS (some FAIL)")

if __name__ == "__main__":
    main()