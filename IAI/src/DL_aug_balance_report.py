"""1.6 - Augmentation + balance report (writing step, data recomputed)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import pandas as pd

from DL_data import load_manifest
from DL_augment import plan_augmentation


RATIONALE = """
RATIONALE (DL report Section 3)

Source-data limitation being targeted (ML L16):
  Classical-ML features (blob_area_ratio, projection bins) were absolute
  measurements and collapsed under cross-clip scale shift. val (clip 5)
  and test (clip 1) crops differ in scale from train (clips 2-4). ML sealed
  test macro-F1 = 0.2607, CV 0.7193 (leaky), val 0.3425. Recovery via CNN
  requires the model to see shift on those axes during training.

Chosen augmentation methods and why:
  - rotation +/-10 deg     : within-class pose jitter only. Numerals
                             2/3/5/6/9 change identity under flips or large
                             rotation (ML L6 6/9 rotation ambiguity). Bound
                             at +/-10 deg so the numeral stays itself.
  - scale 0.85-1.15        : directly targets the L16 scale-shift axis.
                             Wider range would blur the 1-2 px numeral
                             stroke seen at source (~45 px crop, 1.5).
  - translate +/-8%        : camera/ball recentring jitter. Keeps numeral
                             in frame; BORDER_REFLECT_101 avoids black
                             corner artefacts.
  - brightness +/-15%      : lighting / render jitter, kept modest so
                             white numeral vs coloured ball contrast holds.
  - contrast 0.85-1.15     : mild; improves robustness to clip-level
                             exposure differences.
  - Gaussian noise sigma 3 : tiny additive noise (3/255). Prevents exact
                             pixel memorisation; edges stay crisp.

Methods deliberately EXCLUDED:
  - horizontal/vertical flip: swaps 2<->5, 6<->9 (identity swap -> label
                             noise). 1.2 self-test asserts no flip.
  - rotation > +/-10 deg   : same identity risk.
  - shear / cutout over numeral : would destroy the numeral region.
  - colour-channel permutation  : ball colours are class-informative for
                             solid vs stripe, but numerals live on white;
                             channel shuffle adds no useful signal and can
                             confuse colour cues.

Class balancing via augmentation:
  - train imbalance before: C1=43 vs C5=C10=5 -> 8.6:1 (SEVERE).
  - plan (1.2): base x3 for every class; thin classes (<10 train rows:
    C3, C5, C10, C13) boosted to 30.
  - imbalance after: 129/30 = 4.3:1 (halved).
  - Do NOT use class_weight in Keras loss for the CNN. Augmentation is
    the balancing lever; class_weight already applied in ML is not reused
    here (different mechanism, CNN learns regions rather than thresholds).

Evidence links:
  - policy constants        : config_dl.AUG_* (1.2)
  - no-flip assert (numeric): 1.2 self-test, 20/20 asymmetric trials
  - visual grid             : DL\figures\aug_preview\aug_preview_grid.png
  - per-class aug rows      : DL\figures\aug_preview\aug_preview_C01..15.png
  - preprocessing evidence  : DL\figures\preprocess_before_after.png,
                              DL\log-devTracker3\1.5_preprocess.txt
  - source size finding     : crops ~45 px (1.5); resize 46->64 upsamples
"""


def main():
    m = load_manifest()
    train = m[m["role"] == "train"].reset_index(drop=True)
    counts = train["label"].value_counts().to_dict()
    plan = plan_augmentation(counts)

    rows = []
    for cid in C.CLASS_IDS:
        p = plan[cid]
        rows.append({"class": cid, "orig": p["orig"],
                     "added": p["added"], "target": p["target"]})
    df = pd.DataFrame(rows)

    tot_o = int(df["orig"].sum())
    tot_a = int(df["added"].sum())
    tot_t = int(df["target"].sum())
    max_o = int(df["orig"].max());  min_o = int(df["orig"].min())
    max_t = int(df["target"].max()); min_t = int(df["target"].min())
    ratio_o = max_o / min_o
    ratio_t = max_t / min_t

    thin = [cid for cid in C.CLASS_IDS if counts.get(cid, 0) < C.AUG_THIN_CLASS_MIN]

    lines = []
    def emit(s):
        print(s); lines.append(s)

    emit("=" * 76)
    emit("1.6 AUGMENTATION + BALANCE REPORT  (DL report Section 3 evidence)")
    emit("=" * 76)
    emit(f"manifest train rows : {len(train)}  (classes: {train['label'].nunique()})")
    emit(f"thin classes (<{C.AUG_THIN_CLASS_MIN} train): {thin}")
    emit("")
    emit("Per-class train counts (orig -> target, added):")
    emit(f"  {'class':>5}  {'orig':>5}  {'added':>5}  {'target':>6}")
    for _, r in df.iterrows():
        emit(f"  C{int(r['class']):<4d}  {int(r['orig']):>5d}  "
             f"{int(r['added']):>5d}  {int(r['target']):>6d}")
    emit("")
    emit(f"totals              : orig={tot_o}  added={tot_a}  target={tot_t}")
    emit(f"imbalance before    : max/min = {max_o}/{min_o} = {ratio_o:.2f} : 1")
    emit(f"imbalance after     : max/min = {max_t}/{min_t} = {ratio_t:.2f} : 1")
    emit(f"halved              : {ratio_o:.2f} -> {ratio_t:.2f} "
         f"(factor {ratio_o/ratio_t:.2f}x)")

    emit("")
    emit(RATIONALE)

    emit("")
    emit("ARTEFACTS")
    emit("  policy constants    : src\\DL_augment.py, config_dl.AUG_*")
    emit("  preview grid        : DL\\figures\\aug_preview\\aug_preview_grid.png")
    emit("  15 per-class rows   : DL\\figures\\aug_preview\\aug_preview_C*.png")
    emit("  preprocessing proof : DL\\figures\\preprocess_before_after.png")
    emit("  preprocessing log   : DL\\log-devTracker3\\1.5_preprocess.txt")
    emit("")
    emit("PASS")

    out = Path(C.DL_LOGS_DIR) / "1.6_aug_balance.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()