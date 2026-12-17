"""3.1 - Transfer learning model: MobileNetV2 base + classifier head."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf

from DL_cnn_custom import MacroF1


def build_transfer_model(input_shape=(C.IMG_SIZE_TRANSFER, C.IMG_SIZE_TRANSFER, C.CHANNELS),
                         n_classes=C.N_CLASSES,
                         dropout=0.3,
                         unfreeze_last_n=0):
    """MobileNetV2 base + GAP + Dropout + Dense(n_classes, softmax).

    unfreeze_last_n=0 (default): base fully frozen (3.1).
    unfreeze_last_n>0: last N base layers trainable (3.3 fine-tune).

    Input expected: float32 [0, 1]. Rescaling(2, -1) converts to [-1, 1]
    which is MobileNetV2's expected range (equivalent to preprocess_input
    on [0, 255] data). Rescaling is INSIDE the model so deployment (5.1)
    does not need to know the preprocess mode.
    """
    L = tf.keras.layers

    inputs = tf.keras.Input(shape=input_shape)
    x = L.Rescaling(scale=2.0, offset=-1.0)(inputs)

    base = tf.keras.applications.MobileNetV2(
        weights="imagenet", include_top=False, input_shape=input_shape
    )

    if unfreeze_last_n == 0:
        base.trainable = False
        # training=False keeps BN in inference mode -> ImageNet running stats
        # are preserved; without this, BN moving stats would drift on our data.
        x = base(x, training=False)
    else:
        for layer in base.layers[:-unfreeze_last_n]:
            layer.trainable = False
        # training propagates from fit -> BN updates during fine-tuning
        x = base(x)

    x = L.GlobalAveragePooling2D()(x)
    x = L.Dropout(dropout)(x)
    outputs = L.Dense(n_classes, activation="softmax")(x)

    model = tf.keras.Model(inputs, outputs, name="transfer_mobilenetv2")
    return model


def compile_transfer(model, lr=1e-3, optimizer="adam"):
    if optimizer == "adam":
        opt = tf.keras.optimizers.Adam(learning_rate=lr)
    elif optimizer == "sgd":
        opt = tf.keras.optimizers.SGD(learning_rate=lr, momentum=0.9)
    else:
        raise ValueError(f"unknown optimizer: {optimizer}")
    model.compile(
        optimizer=opt,
        loss=tf.keras.losses.SparseCategoricalCrossentropy(),
        metrics=[tf.keras.metrics.SparseCategoricalAccuracy(name="accuracy"),
                 MacroF1(num_classes=C.N_CLASSES)],
    )
    return model


if __name__ == "__main__":
    print("== 3.1 TRANSFER LEARNING MODEL DEFINITION ==")

    model = build_transfer_model()
    compile_transfer(model, lr=1e-3)

    print("\n-- model summary --")
    model.summary()

    n_total       = model.count_params()
    n_trainable   = int(sum(np.prod(w.shape) for w in model.trainable_weights))
    n_nontrainable = n_total - n_trainable
    n_trainable_w = len(model.trainable_weights)

    print()
    print(f"input_shape              : {(C.IMG_SIZE_TRANSFER, C.IMG_SIZE_TRANSFER, C.CHANNELS)}")
    print(f"n_classes                : {C.N_CLASSES}")
    print(f"total params             : {n_total}")
    print(f"trainable params         : {n_trainable}")
    print(f"non-trainable params     : {n_nontrainable}")
    print(f"trainable weight tensors : {n_trainable_w}")
    print(f"optimizer                : {model.optimizer.__class__.__name__} "
          f"(lr={float(model.optimizer.learning_rate.numpy()):.4g})")
    print(f"loss                     : {model.loss.__class__.__name__}")
    print(f"metrics                  : accuracy, macro_f1 (MacroF1)")

    # --- base frozen check ---
    print("\n-- base frozen check --")
    ratio = n_trainable / n_total
    print(f"trainable/total ratio : {ratio:.5f} (expect ~0.008 — Dense head only)")
    assert n_trainable < 50000, (
        f"too many trainable params: {n_trainable} (base not frozen?)"
    )
    assert n_nontrainable > 1000000, (
        f"base appears too small: {n_nontrainable} (ImageNet weights not loaded?)"
    )
    assert n_trainable_w <= 5, (
        f"expected <=5 trainable weight tensors (Dense kernel+bias + maybe a few), "
        f"got {n_trainable_w}"
    )
    print("OK: base frozen, only Dense(15) head trainable")

    # --- Rescaling sanity check ---
    print("\n-- Rescaling sanity (0.0, 0.5, 1.0 -> -1.0, 0.0, 1.0) --")
    mini = tf.keras.Sequential([
        tf.keras.Input(shape=(2, 2, 3)),
        tf.keras.layers.Rescaling(scale=2.0, offset=-1.0),
    ])
    t = np.zeros((1, 2, 2, 3), dtype=np.float32)
    t[0, :, :, 0] = 0.0
    t[0, :, :, 1] = 0.5
    t[0, :, :, 2] = 1.0
    out = mini(t).numpy()
    ch_means = [float(out[0, :, :, i].mean()) for i in range(3)]
    print(f"channel means after rescaling: {ch_means} (expect [-1.0, 0.0, 1.0])")
    assert abs(ch_means[0] - (-1.0)) < 1e-5
    assert abs(ch_means[1] - 0.0) < 1e-5
    assert abs(ch_means[2] - 1.0) < 1e-5

    # --- forward-pass shape smoke ---
    print("\n-- forward-pass shape smoke --")
    x = tf.random.uniform(
        (2, C.IMG_SIZE_TRANSFER, C.IMG_SIZE_TRANSFER, C.CHANNELS),
        minval=0.0, maxval=1.0,
    )
    y = model(x, training=False)
    print(f"input  : {tuple(x.shape)} {x.dtype} range 0..1")
    print(f"output : {tuple(y.shape)} {y.dtype} "
          f"row_sum0={float(tf.reduce_sum(y[0]).numpy()):.4f}")
    assert tuple(y.shape) == (2, C.N_CLASSES)
    assert y.dtype == tf.float32
    assert abs(float(tf.reduce_sum(y[0]).numpy()) - 1.0) < 1e-4

    print("\nPASS")