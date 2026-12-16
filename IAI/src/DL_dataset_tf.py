"""1.4 - tf.data pipelines for train (augmented), val and test."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import tensorflow as tf

from DL_data import load_manifest
from DL_augment import augment_image, plan_augmentation


def _load_resize(path, size):
    img = tf.io.read_file(path)
    img = tf.image.decode_png(img, channels=3)
    img = tf.image.resize(img, [size, size])
    img = tf.cast(img, tf.float32) / 255.0
    return img


def _aug_or_passthrough(img, seed):
    """py_function target: seed==0 -> passthrough; else augment."""
    s = int(seed.numpy())
    if s == 0:
        return img.numpy()
    return augment_image(img.numpy(), np.random.default_rng(s))


def build_train_plan():
    """Expand train rows to plan targets. Returns list of
    (rel_path, label, clip_id, aug_seed) with aug_seed==0 for originals."""
    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)
    counts = train["label"].value_counts().to_dict()
    plan = plan_augmentation(counts)

    rows = []
    counter = 0
    for cid in C.CLASS_IDS:
        sub = train[train["label"] == cid].reset_index(drop=True)
        n_orig = len(sub)
        n_target = plan[cid]["target"]
        n_add = max(0, n_target - n_orig)

        for _, r in sub.iterrows():
            rows.append((r["rel_path"], cid, int(r["clip_id"]), 0))

        for i in range(n_add):
            src = sub.iloc[i % n_orig]
            seed = C.SEED + 100000 + counter
            counter += 1
            rows.append((src["rel_path"], cid, int(src["clip_id"]), seed))

    return rows


def _to_arrays(rows):
    paths  = [r[0] for r in rows]
    labels = np.asarray([r[1] for r in rows], dtype=np.int32)
    clips  = np.asarray([r[2] for r in rows], dtype=np.int32)
    seeds  = np.asarray([r[3] for r in rows], dtype=np.int32)
    return paths, labels, clips, seeds


def make_dataset(role, size, batch_size=32, augment=False, shuffle=False):
    """role in {train,val,test}; augment only valid for role=='train'."""
    if role == "train" and augment:
        rows = build_train_plan()
    else:
        m = load_manifest()
        sub = m[m["role"] == role].reset_index(drop=True)
        rows = [(r["rel_path"], int(r["label"]), int(r["clip_id"]), 0)
                for _, r in sub.iterrows()]

    paths, labels, clips, seeds = _to_arrays(rows)
    ds = tf.data.Dataset.from_tensor_slices((paths, labels, clips, seeds))

    def _map(path, label, clip, seed):
        img = _load_resize(path, size)
        img = tf.py_function(_aug_or_passthrough, [img, seed], tf.float32)
        img.set_shape([size, size, 3])
        return img, label, clip

    ds = ds.map(_map, num_parallel_calls=tf.data.AUTOTUNE)
    if shuffle:
        ds = ds.shuffle(buffer_size=len(rows), seed=C.SEED,
                        reshuffle_each_iteration=False)
    ds = ds.batch(batch_size).prefetch(tf.data.AUTOTUNE)
    return ds


def _label_hist(ds):
    arr = []
    for _, y, _ in ds:
        arr.append(y.numpy())
    y = np.concatenate(arr)
    vals, cnts = np.unique(y, return_counts=True)
    return dict(zip(vals.tolist(), cnts.tolist()))


if __name__ == "__main__":
    print("== 1.4 TF.DATA SELF-TEST ==")
    for role, aug, shuf in [("train", True, True),
                            ("val",   False, False),
                            ("test",  False, False)]:
        for size in (C.IMG_SIZE_CUSTOM, C.IMG_SIZE_TRANSFER):
            ds = make_dataset(role, size, batch_size=32,
                              augment=aug, shuffle=shuf)
            X, y, c = next(iter(ds))
            print(f"{role:5s} size={size} aug={aug} "
                  f"batch: X={tuple(X.shape)} {X.dtype} "
                  f"min={float(X.numpy().min()):.3f} "
                  f"max={float(X.numpy().max()):.3f} "
                  f"y={tuple(y.shape)} {y.dtype} "
                  f"clip={tuple(c.shape)} {c.dtype}")
            assert X.shape[1:] == (size, size, 3)
            assert X.dtype == tf.float32
            assert y.dtype == tf.int32 and c.dtype == tf.int32
            assert not np.isnan(X.numpy()).any()
            assert float(X.numpy().min()) >= 0.0
            assert float(X.numpy().max()) <= 1.0

    print("\n-- full-size label counts (batch over all) --")
    for role, aug in [("train", True), ("train", False),
                      ("val", False), ("test", False)]:
        ds = make_dataset(role, C.IMG_SIZE_CUSTOM, batch_size=32,
                          augment=aug, shuffle=False)
        h = _label_hist(ds)
        n = sum(h.values())
        print(f"{role:5s} aug={aug}  total={n}  hist={dict(sorted(h.items()))}")
        if role == "train" and aug:
            assert n == 783, n
            thin = [3, 5, 10, 13]
            for c in thin:
                assert h[c] == 30, (c, h.get(c))
        if role == "train" and not aug:
            assert n == 245
        if role == "val":
            assert n == 128
        if role == "test":
            assert n == 119

    print("\nPASS")