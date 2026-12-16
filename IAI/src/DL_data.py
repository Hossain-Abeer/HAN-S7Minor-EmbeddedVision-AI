"""1.1 - DL data loader. Reads manifest, loads images, returns arrays."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import pandas as pd
import cv2


def load_manifest():
    return pd.read_csv(C.MANIFEST_CSV)


def load_image(path, size, mode="standard"):
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)
    img = img.astype("float32")
    if mode == "standard":
        img /= 255.0
    elif mode == "transfer":
        from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
        img = preprocess_input(img)
    else:
        raise ValueError(mode)
    return img


def build_arrays(role, size, mode="standard"):
    df = load_manifest()
    sub = df[df["role"] == role].reset_index(drop=True)
    X = np.stack([load_image(p, size, mode) for p in sub["rel_path"]], axis=0)
    y = sub["label"].to_numpy(dtype=np.int64)
    clip_id = sub["clip_id"].to_numpy(dtype=np.int64)
    return X, y, clip_id


if __name__ == "__main__":
    m = load_manifest()
    print(f"manifest rows: {len(m)}")
    print("roles:", m.groupby("role").size().to_dict())
    print("classes/role:", m.groupby("role")["label"].nunique().to_dict())
    print("clips/role:", {r: sorted(m[m.role == r]["clip_id"].unique().tolist())
                          for r in C.ROLES})
    for size in (C.IMG_SIZE_CUSTOM, C.IMG_SIZE_TRANSFER):
        print(f"\n--- size {size} (mode=standard) ---")
        for role in C.ROLES:
            X, y, c = build_arrays(role, size)
            print(f"{role}: shape={X.shape} dtype={X.dtype} "
                  f"min={X.min():.3f} max={X.max():.3f} "
                  f"classes={len(set(y.tolist()))} "
                  f"clips={sorted(set(c.tolist()))}")
    print("\nPASS")