"""1.2 - DL augmentation module. Train-only, no flips.

augment_image(img, rng)         : one augmented float32 [0,1] copy
plan_augmentation(class_counts) : per-class target counts + total
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import cv2


def _affine(img, angle_deg, scale, tx, ty):
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle_deg, scale)
    M[0, 2] += tx * w
    M[1, 2] += ty * h
    return cv2.warpAffine(img, M, (w, h),
                          borderMode=cv2.BORDER_REFLECT_101)


def augment_image(img, rng):
    """img: float32 HxWx3 in [0,1]. Returns augmented float32 same shape.
    No horizontal/vertical flip. Rotation within +/-AUG_ROTATION_DEG."""
    angle = float(rng.uniform(-C.AUG_ROTATION_DEG, C.AUG_ROTATION_DEG))
    scale = float(rng.uniform(C.AUG_SCALE_MIN, C.AUG_SCALE_MAX))
    tx    = float(rng.uniform(-C.AUG_TRANSLATE_PCT, C.AUG_TRANSLATE_PCT))
    ty    = float(rng.uniform(-C.AUG_TRANSLATE_PCT, C.AUG_TRANSLATE_PCT))
    out = _affine(img, angle, scale, tx, ty)

    b = 1.0 + float(rng.uniform(-C.AUG_BRIGHTNESS, C.AUG_BRIGHTNESS))
    out = out * b

    c = float(rng.uniform(C.AUG_CONTRAST_MIN, C.AUG_CONTRAST_MAX))
    m = float(out.mean())
    out = (out - m) * c + m

    if C.AUG_NOISE_SIGMA > 0:
        noise = rng.normal(0.0, C.AUG_NOISE_SIGMA / 255.0,
                           out.shape).astype("float32")
        out = out + noise

    return np.clip(out, 0.0, 1.0).astype("float32")


def plan_augmentation(class_counts):
    """Per-class plan: orig -> target with base x3, thin-class boost to
    AUG_THIN_CLASS_TARGET, then global cap AUG_MAX_TRAIN_TOTAL."""
    plan = {}
    total = 0
    for cid in C.CLASS_IDS:
        n = int(class_counts.get(cid, 0))
        target = n * C.AUG_BASE_FACTOR
        if n < C.AUG_THIN_CLASS_MIN:
            target = max(target, C.AUG_THIN_CLASS_TARGET)
        plan[cid] = {"orig": n, "target": target, "added": target - n}
        total += target
    if total > C.AUG_MAX_TRAIN_TOTAL:
        sc = C.AUG_MAX_TRAIN_TOTAL / total
        for cid in plan:
            t = max(plan[cid]["orig"], int(plan[cid]["target"] * sc))
            plan[cid]["target"] = t
            plan[cid]["added"] = t - plan[cid]["orig"]
    return plan


if __name__ == "__main__":
    from DL_data import load_manifest, load_image

    m = load_manifest()
    train = m[m["role"] == "train"]
    counts = train["label"].value_counts().to_dict()
    plan = plan_augmentation(counts)

    print("== 1.2 AUGMENTATION SELF-TEST ==")
    print("train class counts:", {k: int(v) for k, v in sorted(counts.items())})
    print("\nplan (orig -> target, added):")
    for cid in C.CLASS_IDS:
        p = plan[cid]
        print(f"  C{cid:2d}: {p['orig']:3d} -> {p['target']:3d}  (+{p['added']:3d})")
    tot_o = sum(p["orig"]   for p in plan.values())
    tot_t = sum(p["target"] for p in plan.values())
    tmax  = max(p["target"] for p in plan.values())
    tmin  = min(p["target"] for p in plan.values())
    print(f"total: {tot_o} -> {tot_t}   new max/min: {tmax}/{tmin} = {tmax/tmin:.2f}")

    print("\n-- shape/dtype/range smoke --")
    rng = np.random.default_rng(C.SEED)
    for cid in (1, 5, 10, 12):
        row = train[train["label"] == cid].iloc[0]
        img = load_image(row["rel_path"], C.IMG_SIZE_CUSTOM, mode="standard")
        out = augment_image(img, rng)
        print(f"C{cid:2d}: in {img.shape} {img.dtype} -> out {out.shape} {out.dtype} "
              f"min={out.min():.3f} max={out.max():.3f}")
        assert out.shape == img.shape and out.dtype == img.dtype
        assert 0.0 <= out.min() and out.max() <= 1.0

    print("\n-- no-flip behavioural test (20 trials, asymmetric input) --")
    left  = np.ones((64, 32, 3), dtype=np.float32)
    right = np.zeros((64, 32, 3), dtype=np.float32)
    asym  = np.hstack([left, right])
    rng   = np.random.default_rng(C.SEED + 1)
    diffs = []
    for _ in range(20):
        out = augment_image(asym, rng)
        diffs.append(float(out[:, :32].mean() - out[:, 32:].mean()))
    print(f"left-right mean diff: min={min(diffs):.3f} max={max(diffs):.3f}")
    assert min(diffs) > 0.0, f"flip suspected: {diffs}"
    print("no flip detected (all diffs positive)")

    print("\n-- determinism test --")
    img = load_image(train.iloc[0]["rel_path"], C.IMG_SIZE_CUSTOM)
    a = augment_image(img, np.random.default_rng(123))
    b = augment_image(img, np.random.default_rng(123))
    d = float(np.max(np.abs(a - b)))
    print(f"same-seed delta: {d:.2e}")
    assert d == 0.0

    print("\n-- metadata untouched --")
    s = train.iloc[0]
    print(f"sample label={s['label']} clip_id={s['clip_id']} "
          f"(augment_image has no metadata args -> cannot mutate)")
    print("\nPASS")