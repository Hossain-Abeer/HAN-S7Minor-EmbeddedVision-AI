"""1.5 - Preprocessing sanity + before/after visualisation."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from DL_data import load_manifest
from DL_augment import augment_image


def load_raw_bgr(path):
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return img


def preprocess(bgr, size):
    """Matches DL_data.load_image chain: BGR->RGB, resize, /255."""
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    res = cv2.resize(rgb, (size, size), interpolation=cv2.INTER_AREA)
    f = res.astype("float32") / 255.0
    return rgb, res, f


def main():
    print("== 1.5 PREPROCESSING SANITY + BEFORE/AFTER ==")
    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)
    size = C.IMG_SIZE_CUSTOM

    classes = (1, 5, 10)
    fig_cells = []
    stat_blocks = []

    for cid in classes:
        sub = train[train["label"] == cid]
        if len(sub) == 0:
            raise RuntimeError(f"no train samples for class {cid}")
        row = sub.iloc[0]
        bgr = load_raw_bgr(row["rel_path"])
        raw_h, raw_w = bgr.shape[:2]

        rgb, res, f = preprocess(bgr, size)
        rng = np.random.default_rng(C.SEED + cid)
        aug = augment_image(f, rng)

        raw_bgr_mean = bgr.mean(axis=(0, 1)).round(1).tolist()
        res_rgb_mean = res.mean(axis=(0, 1)).round(1).tolist()

        block = (
            f"C{cid:2d} {row['filename']}\n"
            f"  raw   : shape={raw_h}x{raw_w}  dtype=uint8  BGR  "
            f"mean_bgr={raw_bgr_mean}  min={int(bgr.min())}  max={int(bgr.max())}\n"
            f"  step1 : BGR->RGB                shape={rgb.shape}  RGB  uint8\n"
            f"  step2 : resize INTER_AREA 64x64 shape={res.shape}  RGB  uint8  "
            f"mean_rgb={res_rgb_mean}\n"
            f"  step3 : cast float32 /255       shape={f.shape}  float32  "
            f"min={f.min():.3f}  max={f.max():.3f}  "
            f"mean={f.mean():.3f}  std={f.std():.3f}\n"
            f"  aug   : augment_image (seed={C.SEED+cid}) shape={aug.shape}  "
            f"float32  min={aug.min():.3f}  max={aug.max():.3f}  "
            f"mean={aug.mean():.3f}  std={aug.std():.3f}"
        )
        stat_blocks.append(block)
        print(block)
        print()
        fig_cells.append((cid, rgb, f, aug))

    # figure: 3 rows (classes) x 3 cols (raw, preprocessed, augmented)
    n_rows = len(classes); n_cols = 3
    col_titles = ["raw crop (shown as RGB)",
                  "preprocessed 64×64 /255",
                  "augmented"]
    fig, axes = plt.subplots(n_rows, n_cols,
                             figsize=(n_cols * 2.6, n_rows * 2.6))
    for r, (cid, raw_disp, f, aug) in enumerate(fig_cells):
        axes[r, 0].imshow(raw_disp)
        axes[r, 1].imshow(f)
        axes[r, 2].imshow(np.clip(aug, 0, 1))
        for c in range(n_cols):
            axes[r, c].axis("off")
            if r == 0:
                axes[r, c].set_title(col_titles[c], fontsize=10)
        axes[r, 0].set_ylabel(f"C{cid}", rotation=0, labelpad=20,
                              fontsize=11, va="center")
    plt.tight_layout()
    out = Path(C.DL_FIG_DIR) / "preprocess_before_after.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"wrote {out}")

    # artefact log
    logp = Path(C.DL_LOGS_DIR) / "1.5_preprocess.txt"
    logp.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "1.5 PREPROCESSING BEFORE/AFTER\n" + "=" * 60 + "\n"
        "Pipeline steps (all in DL_data.load_image):\n"
        "  1. cv2.imread(path)          -> BGR uint8, source ~30-50px crops\n"
        "  2. cv2.cvtColor BGR->RGB\n"
        "  3. cv2.resize INTER_AREA     -> 64x64 (or 96 for transfer)\n"
        "  4. cast float32, / 255.0     -> [0, 1]\n"
        "  5. augment_image (train-only)\n"
        + "=" * 60 + "\n\n"
    )
    logp.write_text(header + "\n\n".join(stat_blocks) + "\n",
                    encoding="utf-8")
    print(f"wrote {logp}")

    # asserts
    for cid, raw_disp, f, aug in fig_cells:
        assert f.shape == (size, size, 3) and f.dtype == np.float32
        assert 0.0 <= float(f.min()) and float(f.max()) <= 1.0
        assert aug.shape == f.shape and aug.dtype == np.float32
        assert 0.0 <= float(aug.min()) and float(aug.max()) <= 1.0
    print("\nPASS")


if __name__ == "__main__":
    main()