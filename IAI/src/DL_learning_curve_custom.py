"""2.5 - Custom CNN learning curves from 2.2_histories.json."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def _tail_slope(ys, k=5):
    """Slope of a linear fit to the last k points (fewer if history short)."""
    ys = np.asarray(ys, dtype=float)
    if len(ys) < 2:
        return 0.0
    ys = ys[-k:]
    xs = np.arange(len(ys), dtype=float)
    return float(np.polyfit(xs, ys, 1)[0])

def main():
    print("== 2.5 CUSTOM CNN LEARNING CURVES ==")
    hist_path = Path(C.DL_LOGS_DIR) / "2.2_histories.json"
    data = json.loads(hist_path.read_text(encoding="utf-8"))

    fold_reports = data["fold_reports"]
    fold_histories = data["fold_histories"]
    n_folds = len(fold_histories)
    print(f"loaded {hist_path}  ({n_folds} folds)")

    colors = ["tab:red", "tab:green", "tab:blue"]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    print("\n-- per-fold summary --")
    print(f"{'fold':>5} {'val_clip':>8} {'epochs':>7} {'best_ep':>8} "
          f"{'end_train_f1':>12} {'end_val_f1':>10} {'gap':>7} "
          f"{'val_tail_slope':>14}")

    for i, (fh, fr) in enumerate(zip(fold_histories, fold_reports)):
        c = colors[i % len(colors)]
        val_clip = fh["val_clip"]
        ep = np.arange(1, len(fh["loss"]) + 1)

        tr_f1 = fh["macro_f1"]
        va_f1 = fh["val_macro_f1"]
        tr_loss = fh["loss"]
        va_loss = fh["val_loss"]

        # --- macro-F1 panel ---
        axes[0].plot(ep, tr_f1, color=c, linestyle="-",
                     label=f"F{i+1} train (clip {fr['train_clips']})")
        axes[0].plot(ep, va_f1, color=c, linestyle="--",
                     label=f"F{i+1} val (clip {val_clip})")
        # star at best epoch
        be = fr["best_epoch"]
        bv = fr["best_val_macro_f1"]
        axes[0].scatter([be], [bv], color=c, marker="*", s=220,
                        edgecolor="black", linewidth=0.6, zorder=5)

        # --- loss panel ---
        axes[1].plot(ep, tr_loss, color=c, linestyle="-",
                     label=f"F{i+1} train")
        axes[1].plot(ep, va_loss, color=c, linestyle="--",
                     label=f"F{i+1} val (clip {val_clip})")

        # print row
        end_tr = float(tr_f1[-1])
        end_va = float(va_f1[-1])
        gap = end_tr - end_va
        ts = _tail_slope(va_f1, k=5)
        print(f"{fr['fold']:>5} {val_clip:>8} {len(ep):>7} {be:>8} "
              f"{end_tr:>12.4f} {end_va:>10.4f} {gap:>7.3f} {ts:>14.4f}")

    axes[0].set_title("Custom CNN — macro-F1 (train vs val), LeaveOneGroupOut")
    axes[0].set_xlabel("epoch")
    axes[0].set_ylabel("macro-F1 (15 classes)")
    axes[0].grid(alpha=0.3)
    axes[0].legend(fontsize=8, loc="best")

    axes[1].set_title("Custom CNN — loss (train vs val), LeaveOneGroupOut")
    axes[1].set_xlabel("epoch")
    axes[1].set_ylabel("SparseCategoricalCrossentropy")
    axes[1].grid(alpha=0.3)
    axes[1].legend(fontsize=8, loc="best")

    plt.tight_layout()
    out = Path(C.DL_FIG_DIR) / "custom_learning_curve.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"\nwrote {out}")

    # simple heuristic verdict (informational, NOT acted on)
    print("\n-- bias/variance heuristic (informational) --")
# [2.5] heuristic fix: use PEAK val_macro_f1 for classification (not end value).
# A coalescing fold can dip after its peak (e.g. fold 2 peak 0.933 at epoch 26,
# end 0.863 at epoch 30 due to 2.2's max_epochs cap); end value understates
# learning. Classify by peak, report both peak and end.
    """
    for fr, fh in zip(fold_reports, fold_histories):
        gap = float(fh["macro_f1"][-1]) - float(fh["val_macro_f1"][-1])
        ts = _tail_slope(fh["val_macro_f1"], k=5)
        if gap > 0.20 and ts <= 0.0:
            v = "overfit (large gap, val not improving)"
        elif ts > 0.005:
            v = "still learning (val rising at tail)"
        elif gap < 0.05 and ts <= 0.005:
            v = "well-fit plateau"
        else:
            v = "collapse / poor fit"
        print(f"  fold {fr['fold']} (val clip {fr['val_clip']}): "
              f"gap={gap:.3f}, tail_slope={ts:+.4f} -> {v}")
    """
    for fr, fh in zip(fold_reports, fold_histories):
        peak_val = float(max(fh["val_macro_f1"]))
        end_val  = float(fh["val_macro_f1"][-1])
        gap = float(fh["macro_f1"][-1]) - end_val
        ts = _tail_slope(fh["val_macro_f1"], k=5)
        if peak_val >= 0.50:
            v = f"learned (peak val={peak_val:.3f}, end={end_val:.3f})"
        elif gap > 0.20 and peak_val < 0.10:
            v = "overfit (train learned, val failed)"
        elif peak_val < 0.10 and end_val < 0.10:
            v = "collapse (never learned val)"
        else:
            v = "ambiguous"
        print(f"  fold {fr['fold']} (val clip {fr['val_clip']}): "
              f"gap={gap:.3f}, peak_val={peak_val:.3f}, tail_slope={ts:+.4f} -> {v}")

    # sanity: figure exists, sizes plausible
    assert out.exists()
    print(f"figure size: {out.stat().st_size} B")
    print("\nPASS")

if __name__ == "__main__":
    main()