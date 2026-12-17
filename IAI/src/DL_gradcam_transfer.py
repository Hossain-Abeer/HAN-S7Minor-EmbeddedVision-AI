"""3.6 - Grad-CAM on the transfer model (val crops)."""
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


def find_base_and_target(model):
    """Locate the MobileNetV2 base Functional and its last activation layer."""
    base = None
    for layer in model.layers:
        if isinstance(layer, tf.keras.Model):
            base = layer
            break
    if base is None:
        raise RuntimeError("no Functional base found inside model")

    for name in ("out_relu", "Conv_1", "block_16_project"):
        try:
            return base, base.get_layer(name)
        except ValueError:
            continue
    # Fallback: last layer with 'conv' in name
    for layer in reversed(base.layers):
        if "conv" in layer.name.lower():
            return base, layer
    raise RuntimeError("no conv-like layer found in base")


# [3.6] gradcam: fixed Graph-disconnected error.
#     Original: Model(model.input, [target_layer.output, model.output])
#     target_layer lives inside nested base Functional's graph, not reachable
#     from outer model.input by Keras's graph tracer.
#     Fix: build a submodel of the base (base.input -> out_relu) to expose
#     the intermediate tensor, then rebuild the outer head with the SAME
#     layer instances (weight-shared). Fully connected to a fresh Input.
def gradcam(model, base, x, target_class):
    """Return (heatmap_96x96, predictions_vec, raw_shape).

    x: (96,96,3) float32 [0,1]
    target_class: int 0..14
    """
    target_layer = base.get_layer("out_relu")
    base_sub = tf.keras.Model(inputs=base.input,
                               outputs=target_layer.output)

# [3.6] find head layers by TYPE, not name.
#     Names got auto-suffixed at save time (rescaling_1, dropout_1, etc)
#     because 3.5's 2-stage fit created the transfer model twice in one
#     process (stage 1 + stage 2); Keras global name registry incremented
#     between the two, so stage 2's head layers are *_1. Loading keeps
#     those suffixed names. Find by class instead.
    rescaling = next(l for l in model.layers
                     if isinstance(l, tf.keras.layers.Rescaling))
    gap = next(l for l in model.layers
               if isinstance(l, tf.keras.layers.GlobalAveragePooling2D))
    dropout = next(l for l in model.layers
                   if isinstance(l, tf.keras.layers.Dropout))
    dense = next(l for l in model.layers
                 if isinstance(l, tf.keras.layers.Dense))

    inp = tf.keras.Input(shape=(C.IMG_SIZE_TRANSFER,
                                 C.IMG_SIZE_TRANSFER, 3))
    r = rescaling(inp)
    conv = base_sub(r)              # (None, 3, 3, 1280)
    h = gap(conv)
    h = dropout(h)
    preds = dense(h)
    grad_model = tf.keras.Model(inp, [conv, preds])

    x_tensor = tf.convert_to_tensor(x[None, ...], dtype=tf.float32)
    with tf.GradientTape() as tape:
        conv_out, preds_out = grad_model(x_tensor, training=False)
        class_score = preds_out[:, target_class]

    grads = tape.gradient(class_score, conv_out)
    weights = tf.reduce_mean(grads, axis=(0, 1, 2))
    cam = tf.reduce_sum(conv_out[0] * weights, axis=-1)
    cam = tf.maximum(cam, 0.0)
    cam_max = tf.math.reduce_max(cam)
    if float(cam_max) > 0.0:
        cam = cam / cam_max
    cam = cam.numpy()

    cam_up = tf.image.resize(
        cam[..., None],
        (C.IMG_SIZE_TRANSFER, C.IMG_SIZE_TRANSFER)
    ).numpy()[..., 0]
    return cam_up, preds_out.numpy()[0], cam.shape


def main():
    print("== 3.6 TRANSFER MODEL GRAD-CAM VISUALISATION ==")

    model_path = Path(C.DL_MODELS_DIR) / "transfer_model.keras"
    model = tf.keras.models.load_model(
        str(model_path), compile=False,
        custom_objects={"MacroF1": MacroF1}
    )
    print(f"loaded {model_path}")

    base, target_layer = find_base_and_target(model)
    print(f"base layer         : {base.name}")
    print(f"grad-cam target    : {target_layer.name}")
    try:
        tshape = tuple(target_layer.output.shape)
    except Exception:
        tshape = "?"
    print(f"target output shape: {tshape}")

    # Predict all val samples
    manifest = load_manifest()
    val_df = manifest[manifest["role"] == "val"].reset_index(drop=True)
    print(f"\nval crops: {len(val_df)}")

    X_val = np.stack([load_image(p, C.IMG_SIZE_TRANSFER)
                      for p in val_df["rel_path"]], axis=0)
    y_val = val_df["label"].to_numpy(np.int32) - 1
    proba_val = model.predict(X_val, verbose=0)
    y_pred = proba_val.argmax(-1)
    y_conf = proba_val.max(-1)

    correct_mask = (y_pred == y_val)
    correct_idx = np.where(correct_mask)[0]
    wrong_idx = np.where(~correct_mask)[0]
    print(f"val correct: {int(correct_mask.sum())}/{len(y_val)}, "
          f"wrong: {int((~correct_mask).sum())}")

    picks = []
    if len(correct_idx) > 0:
        hi = correct_idx[np.argmax(y_conf[correct_idx])]
        picks.append(("high_conf_correct", int(hi)))
        srt = correct_idx[np.argsort(y_conf[correct_idx])]
        picks.append(("median_conf_correct",
                      int(srt[len(srt) // 2])))
    if len(wrong_idx) > 0:
        w = wrong_idx[np.argmax(y_conf[wrong_idx])]
        picks.append(("confident_wrong", int(w)))
    elif len(correct_idx) > 1:
        lo = correct_idx[np.argmin(y_conf[correct_idx])]
        picks.append(("low_conf_correct", int(lo)))

    print(f"\nselected {len(picks)} samples:")
    for tag, idx in picks:
        row = val_df.iloc[idx]
        print(f"  {tag:22s} idx={idx}  file={row['filename']}  "
              f"true={row['label']}  pred={y_pred[idx] + 1}  "
              f"conf={y_conf[idx]:.3f}")

    # Grad-CAM per sample
    n = len(picks)
    fig, axes = plt.subplots(n, 3, figsize=(10, 3.4 * n))
    if n == 1:
        axes = axes[np.newaxis, :]

    print("\n-- Grad-CAM stats --")
    for i, (tag, idx) in enumerate(picks):
        row = val_df.iloc[idx]
        img = load_image(row["rel_path"], C.IMG_SIZE_TRANSFER)

        hm, preds, raw_shape = gradcam(
            model, base, img, int(y_pred[idx])
        )

        axes[i, 0].imshow(img)
        axes[i, 0].set_title(
            f"{tag}\ntrue={row['label']} pred={y_pred[idx] + 1} "
            f"conf={y_conf[idx]:.3f}",
            fontsize=9
        )
        axes[i, 0].axis("off")

        axes[i, 1].imshow(hm, cmap="jet")
        axes[i, 1].set_title(
            f"Grad-CAM (raw {raw_shape[0]}x{raw_shape[1]}, "
            f"upsampled to {C.IMG_SIZE_TRANSFER}x{C.IMG_SIZE_TRANSFER})",
            fontsize=9
        )
        axes[i, 1].axis("off")

        axes[i, 2].imshow(img)
        axes[i, 2].imshow(hm, cmap="jet", alpha=0.5)
        axes[i, 2].set_title("Grad-CAM overlay on input", fontsize=9)
        axes[i, 2].axis("off")

        print(f"  {tag:22s} heatmap={hm.shape} "
              f"min={hm.min():.3f} max={hm.max():.3f} "
              f"mean={hm.mean():.3f} "
              f"frac>0.5={float((hm > 0.5).mean()):.3f}")

    plt.tight_layout()
    out_dir = Path(C.DL_FIG_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "transfer_gradcam.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"\nwrote {out} ({out.stat().st_size} B)")

    # per-sample individual figures too (easier to read)
    for tag, idx in picks:
        row = val_df.iloc[idx]
        img = load_image(row["rel_path"], C.IMG_SIZE_TRANSFER)
        hm, _, _ = gradcam(model, base, img, int(y_pred[idx]))

        fig2, ax2 = plt.subplots(1, 3, figsize=(10, 3.4))
        ax2[0].imshow(img)
        ax2[0].set_title(f"input ({tag})", fontsize=9)
        ax2[0].axis("off")
        ax2[1].imshow(hm, cmap="jet")
        ax2[1].set_title("Grad-CAM", fontsize=9)
        ax2[1].axis("off")
        ax2[2].imshow(img)
        ax2[2].imshow(hm, cmap="jet", alpha=0.5)
        ax2[2].set_title("overlay", fontsize=9)
        ax2[2].axis("off")
        plt.tight_layout()
        out_i = out_dir / f"transfer_gradcam_{tag}.png"
        fig2.savefig(out_i, dpi=140)
        plt.close(fig2)
        print(f"wrote {out_i} ({out_i.stat().st_size} B)")

    print("\nPASS")


if __name__ == "__main__":
    main()