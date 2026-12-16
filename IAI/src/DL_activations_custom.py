"""2.6 - Custom CNN layer activation visualisation on one val crop."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from DL_data import load_manifest, load_image
from DL_cnn_custom import MacroF1

def main():
    print("== 2.6 CUSTOM CNN LAYER ACTIVATION VISUALISATION ==")

    model_path = Path(C.DL_MODELS_DIR) / "custom_cnn.keras"
    model = tf.keras.models.load_model(
        str(model_path), compile=False,
        custom_objects={"MacroF1": MacroF1}
    )
    print(f"loaded {model_path}")
    print(f"n layers: {len(model.layers)}")

    print("\n-- model layers --")
    for i, layer in enumerate(model.layers):
        try:
            shape = layer.output.shape
        except Exception:
            shape = "?"
        print(f"  [{i:2d}] {layer.name:<30} "
              f"{layer.__class__.__name__:<22} {shape}")

    # Find conv1/conv2 ReLU outputs (block outputs)
    relu_idx = [i for i, l in enumerate(model.layers)
                if "relu" in l.__class__.__name__.lower()]
    act1_idx, act2_idx = relu_idx[0], relu_idx[1]
    print(f"\nactivation layers: conv1_relu={act1_idx}, conv2_relu={act2_idx}")

    act_model = tf.keras.Model(
        inputs=model.input,
        outputs=[model.layers[act1_idx].output,
                 model.layers[act2_idx].output]
    )

    # Pick ONE val crop (val = clip 5, diagnostic; NOT test clip 1)
    manifest = load_manifest()
    val_df = manifest[manifest["role"] == "val"].reset_index(drop=True)
    print(f"\nval crops: {len(val_df)}")

    # Prefer a thin class (C15) for informativeness; fallback to first val crop
    c15 = val_df[val_df["label"] == 15]
    if len(c15) > 0:
        row = c15.iloc[0]
        why = "thin class C15 (informative)"
    else:
        row = val_df.iloc[0]
        why = "first val crop (C15 absent in val)"
    print(f"picked: {row['filename']}  label={row['label']}  "
          f"clip={row['clip_id']}  ({why})")

    img = load_image(row["rel_path"], C.IMG_SIZE_CUSTOM)
    x = np.expand_dims(img, 0)

    # Classify
    proba = model.predict(x, verbose=0)[0]
    pred = int(np.argmax(proba)) + 1
    true = int(row["label"])
    print(f"true={true} pred={pred} conf={proba.max():.3f}  "
          f"(correct={pred == true})")

    # Activations
    act1, act2 = act_model.predict(x, verbose=0)
    a1 = act1[0]   # (64, 64, 32)
    a2 = act2[0]   # (32, 32, 64)
    print(f"\nconv1 activation shape: {a1.shape}")
    print(f"conv2 activation shape: {a2.shape}")

    def top_k(a, k=8):
        v = a.var(axis=(0, 1))
        return np.argsort(v)[-k:][::-1]

    top1 = top_k(a1, 8)
    top2 = top_k(a2, 8)

    out_dir = Path(C.DL_FIG_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)

    # --- Figure 1: conv1 top-8 ---
    fig, axes = plt.subplots(2, 4, figsize=(10, 5.5))
    for i, ch in enumerate(top1):
        ax = axes[i // 4, i % 4]
        ax.imshow(a1[:, :, ch], cmap="viridis")
        ax.set_title(f"ch{ch} (std={a1[:, :, ch].std():.2f})", fontsize=9)
        ax.axis("off")
    plt.suptitle(
        f"Conv1 activations top-8 by variance | input: {row['filename']}\n"
        f"true={true} pred={pred} conf={proba.max():.3f}",
        fontsize=10
    )
    plt.tight_layout()
    out1 = out_dir / "custom_activations_conv1.png"
    fig.savefig(out1, dpi=140)
    plt.close(fig)
    print(f"wrote {out1}")

    # --- Figure 2: conv2 top-8 ---
    fig, axes = plt.subplots(2, 4, figsize=(10, 5.5))
    for i, ch in enumerate(top2):
        ax = axes[i // 4, i % 4]
        ax.imshow(a2[:, :, ch], cmap="viridis")
        ax.set_title(f"ch{ch} (std={a2[:, :, ch].std():.2f})", fontsize=9)
        ax.axis("off")
    plt.suptitle(
        f"Conv2 activations top-8 by variance | input: {row['filename']}\n"
        f"true={true} pred={pred} conf={proba.max():.3f}",
        fontsize=10
    )
    plt.tight_layout()
    out2 = out_dir / "custom_activations_conv2.png"
    fig.savefig(out2, dpi=140)
    plt.close(fig)
    print(f"wrote {out2}")

    # --- Figure 3: overview ---
    mean1 = a1.mean(axis=-1)
    mean2 = a2.mean(axis=-1)

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5))
    axes[0].imshow(img)
    axes[0].set_title(f"input 64x64 (true={true} pred={pred})", fontsize=10)
    axes[0].axis("off")

    axes[1].imshow(mean1, cmap="viridis")
    axes[1].set_title("conv1 mean over 32 ch (64x64)", fontsize=10)
    axes[1].axis("off")

    axes[2].imshow(mean2, cmap="viridis")
    axes[2].set_title("conv2 mean over 64 ch (32x32)", fontsize=10)
    axes[2].axis("off")

    plt.tight_layout()
    out3 = out_dir / "custom_activations_overview.png"
    fig.savefig(out3, dpi=140)
    plt.close(fig)
    print(f"wrote {out3}")

    # Stats
    print("\n-- activation statistics --")
    print(f"conv1: shape={a1.shape} min={a1.min():.3f} max={a1.max():.3f} "
          f"mean={a1.mean():.3f} nonzero_frac={float((a1 > 0).mean()):.3f}")
    print(f"conv2: shape={a2.shape} min={a2.min():.3f} max={a2.max():.3f} "
          f"mean={a2.mean():.3f} nonzero_frac={float((a2 > 0).mean()):.3f}")

    print("\n-- top-8 channel indices (by variance) --")
    print(f"conv1 top-8 channels: {top1.tolist()}")
    print(f"conv2 top-8 channels: {top2.tolist()}")

    for f in (out1, out2, out3):
        assert f.exists(), f
        print(f"  {f.name}: {f.stat().st_size} B")

    print("\nPASS")


if __name__ == "__main__":
    main()