"""2.1 - Custom CNN definition (64x64x3 -> 15 classes)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf


class MacroF1(tf.keras.metrics.Metric):
    """Confusion-matrix macro-F1 (matches sklearn f1_score average='macro')."""

    def __init__(self, num_classes=C.N_CLASSES, name="macro_f1", **kw):
        super().__init__(name=name, **kw)
        self.num_classes = num_classes
        self.cm = self.add_weight(name="cm",
                                  shape=(num_classes, num_classes),
                                  initializer="zeros")

    def update_state(self, y_true, y_pred, sample_weight=None):
        y_true = tf.cast(tf.reshape(y_true, [-1]), tf.int32)
        if y_pred.shape.rank > 1 and y_pred.shape[-1] == self.num_classes:
            y_pred = tf.argmax(y_pred, axis=-1)
        y_pred = tf.cast(tf.reshape(y_pred, [-1]), tf.int32)
        cm = tf.math.confusion_matrix(y_true, y_pred,
                                      num_classes=self.num_classes,
                                      dtype=tf.float32)
        self.cm.assign_add(cm)

    def result(self):
        cm = self.cm
        tp = tf.linalg.diag_part(cm)
        fp = tf.reduce_sum(cm, axis=0) - tp
        fn = tf.reduce_sum(cm, axis=1) - tp
        eps = tf.keras.backend.epsilon()
        f1 = 2.0 * tp / (2.0 * tp + fp + fn + eps)
        return tf.reduce_mean(f1)

    def reset_state(self):
        self.cm.assign(tf.zeros_like(self.cm))


def build_custom_cnn(input_shape=(C.IMG_SIZE_CUSTOM, C.IMG_SIZE_CUSTOM, C.CHANNELS),
                     n_classes=C.N_CLASSES):
    L = tf.keras.layers
    model = tf.keras.Sequential([
        tf.keras.Input(shape=input_shape),

        L.Conv2D(32, 3, padding="same"), L.BatchNormalization(), L.ReLU(),
        L.MaxPooling2D(2),

        L.Conv2D(64, 3, padding="same"), L.BatchNormalization(), L.ReLU(),
        L.MaxPooling2D(2),

        L.Conv2D(128, 3, padding="same"), L.BatchNormalization(), L.ReLU(),
        L.MaxPooling2D(2),

        L.GlobalAveragePooling2D(),
        L.Dropout(0.3),
        L.Dense(64, activation="relu"),
        L.Dropout(0.2),
        L.Dense(n_classes, activation="softmax"),
    ], name="custom_cnn")
    return model


# [2.1] compile_custom: added optimizer arg (adam / sgd) for HP search
"""
def compile_custom(model, lr=1e-3):
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=lr),
        loss=tf.keras.losses.SparseCategoricalCrossentropy(),
        metrics=[tf.keras.metrics.SparseCategoricalAccuracy(name="accuracy"),
                 MacroF1(num_classes=C.N_CLASSES)],
    )
    return model
"""

# [2.3] CUSTOM CNN HYPERPARAMETER SEARCH: compile model with configurable optimizer (adam | sgd, lr) so HP search (2.3) can grid over optimizer choice; returns compiled model ready for fit(); defaults preserve 2.1/2.2 behavior (adam, lr=1e-3)
def compile_custom(model, lr=1e-3, optimizer="adam"):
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
    print("== 2.1 CUSTOM CNN DEFINITION ==")
    model = build_custom_cnn()
    compile_custom(model)

    """
    lines = []
    def cap(s):
        print(s); lines.append(s)
    """
    cap = print  # tee is sole log; no in-script file write

    model.summary(print_fn=cap)
    n_total = model.count_params()
    n_train = int(sum(np.prod(w.shape) for w in model.trainable_weights))
    cap("")
    cap(f"input_shape      : {(C.IMG_SIZE_CUSTOM, C.IMG_SIZE_CUSTOM, C.CHANNELS)}")
    cap(f"n_classes        : {C.N_CLASSES}")
    cap(f"total params     : {n_total}")
    cap(f"trainable params : {n_train}")
    cap(f"optimizer        : {model.optimizer.__class__.__name__} "
        f"(lr={float(model.optimizer.learning_rate.numpy()):.4g})")
    cap(f"loss             : {model.loss.__class__.__name__}")
    cap(f"metrics          : {[m.name for m in model.compiled_metrics.metrics]}")

    print("\n-- forward-pass shape smoke --")
    x = tf.random.normal((2, C.IMG_SIZE_CUSTOM, C.IMG_SIZE_CUSTOM, C.CHANNELS))
    y = model(x, training=False)
    print(f"input  : {tuple(x.shape)} {x.dtype}")
    print(f"output : {tuple(y.shape)} {y.dtype} "
          f"row_sum0={float(tf.reduce_sum(y[0]).numpy()):.4f}")
    assert tuple(y.shape) == (2, C.N_CLASSES)
    assert y.dtype == tf.float32
    assert abs(float(tf.reduce_sum(y[0]).numpy()) - 1.0) < 1e-4

    """
    out = Path(C.DL_LOGS_DIR) / "2.1_model_summary.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {out}")"""

    print("\nPASS")