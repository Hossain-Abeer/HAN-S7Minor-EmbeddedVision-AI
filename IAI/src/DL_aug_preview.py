"""1.3 - Augmentation preview: 15 classes x (1 orig + 5 aug)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from DL_data import load_manifest, load_image
from DL_augment import augment_image, plan_augmentation


def _save_row(cid, cells, out_path, col_titles):
    fig, axes = plt.subplots(1, len(cells), figsize=(len(cells) * 1.6, 1.8))
    for j, (ax, img) in enumerate(zip(axes, cells)):
        ax.imshow(img)
        ax.set_title(col_titles[j], fontsize=8)
        ax.axis("off")
    fig.suptitle(f"class {cid}", fontsize=10)
    plt.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def main():
    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)

    counts = train["label"].value_counts().to_dict()
    plan = plan_augmentation(counts)

    print("== 1.3 AUG PREVIEW ==")
    print(f"train rows: {len(train)}  classes: {train['label'].nunique()}")
    print("class counts (orig):",
          {k: int(v) for k, v in sorted(counts.items())})

    n_aug = 5
    n_cols = 1 + n_aug
    col_titles = ["orig"] + [f"aug{j}" for j in range(1, n_cols)]

    out_dir = Path(C.AUG_PREVIEW_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)

    grid_rows = []
    seeds_log = []

    for cid in C.CLASS_IDS:
        sub = train[train["label"] == cid]
        if len(sub) == 0:
            raise RuntimeError(f"no train samples for class {cid}")
        sample = sub.iloc[0]
        img = load_image(sample["rel_path"],
                         C.IMG_SIZE_CUSTOM, mode="standard")
        assert img.ndim == 3 and img.shape[2] == 3, img.shape
        assert 0.0 <= img.min() and img.max() <= 1.0

        rng_seed = C.SEED + cid
        rng = np.random.default_rng(rng_seed)
        seeds_log.append((cid, rng_seed, sample["filename"]))

        row = [img]
        for _ in range(n_aug):
            row.append(augment_image(img, rng))
        grid_rows.append(row)

        _save_row(cid, row,
                  out_dir / f"aug_preview_C{cid:02d}.png", col_titles)

    # combined grid (15 rows x 6 cols)
    fig, axes = plt.subplots(C.N_CLASSES, n_cols,
                             figsize=(n_cols * 1.5, C.N_CLASSES * 1.5))
    for r, cid in enumerate(C.CLASS_IDS):
        for c in range(n_cols):
            axes[r, c].imshow(grid_rows[r][c])
            if r == 0:
                axes[r, c].set_title(col_titles[c], fontsize=9)
            axes[r, c].axis("off")
        axes[r, 0].set_ylabel(f"C{cid}", rotation=0,
                              labelpad=15, fontsize=9, va="center")
    plt.tight_layout()
    grid_path = out_dir / "aug_preview_grid.png"
    fig.savefig(grid_path, dpi=120)
    plt.close(fig)
    print(f"\nwrote {grid_path}")
    print(f"wrote 15 per-class rows in {out_dir}")

    print("\n-- per-class sample + seed --")
    for cid, seed, fname in seeds_log:
        print(f"  C{cid:2d} seed={seed} sample={fname}")

    print("\n-- per-class aug counts --")
    for cid in C.CLASS_IDS:
        p = plan[cid]
        print(f"  C{cid:2d}: orig {p['orig']:3d} + aug {p['added']:3d} = target {p['target']:3d}")
    total_orig = sum(p["orig"] for p in plan.values())
    total_aug = sum(p["target"] for p in plan.values())
    print(f"totals: orig={total_orig}  target={total_aug}  added={total_aug - total_orig}")

    assert grid_path.exists()
    for cid in C.CLASS_IDS:
        assert (out_dir / f"aug_preview_C{cid:02d}.png").exists()

    print("\nPASS")


if __name__ == "__main__":
    main()