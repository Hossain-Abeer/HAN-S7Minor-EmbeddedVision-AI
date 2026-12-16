"""0.3 - Build DL manifest from dataset_clean.csv + splits.csv."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import pandas as pd

def main():
    lines = []
    def emit(s):
        print(s); lines.append(s)

    df = pd.read_csv(C.DATASET_CLEAN_CSV)
    emit(f"dataset_clean rows: {len(df)}")
    assert len(df) == 492, f"expected 492 rows, got {len(df)}"

    df["clip_id"] = df["filename"].str.extract(r"clip(\d+)_", expand=False).astype(int)
    df["rel_path"] = df["filename"].apply(
        lambda f: os.path.join(C.CROP_ROOT, *f.split("/"))
    )

    missing = [p for p in df["rel_path"] if not os.path.exists(p)]
    emit(f"missing crop files: {len(missing)}")
    assert not missing, f"missing {len(missing)} crop files"

    rc = df.groupby("role").size().to_dict()
    emit(f"role counts: {rc}")
    assert rc.get("train") == 245 and rc.get("val") == 128 and rc.get("test") == 119

    cr = df.groupby("role")["label"].nunique().to_dict()
    emit(f"classes per role: {cr}")
    assert all(v == 15 for v in cr.values())

    clips = {r: sorted(df[df.role == r]["clip_id"].unique().tolist()) for r in C.ROLES}
    emit(f"clip ids per role: {clips}")
    assert clips["train"] == [2, 3, 4] and clips["val"] == [5] and clips["test"] == [1]

    mat = df.groupby(["role", "label"]).size().unstack(fill_value=0)
    for c in C.CLASS_IDS:
        if c not in mat.columns:
            mat[c] = 0
    mat = mat[C.CLASS_IDS]
    emit("per-role/per-class matrix:")
    emit(mat.to_string())
    emit("class totals:")
    emit(df.groupby("label").size().to_string())

    sp = pd.read_csv(C.SPLITS_CSV)
    m = df.merge(sp, on="filename", how="left", suffixes=("", "_splits"))
    mism = int((m["role"] != m["role_splits"]).sum())
    emit(f"splits role mismatch: {mism}")
    assert mism == 0, "role mismatch between dataset_clean and splits.csv"

    out = df[["filename", "rel_path", "label", "role", "clip_id"]].copy()
    os.makedirs(C.MANIFEST_DIR, exist_ok=True)
    out.to_csv(C.MANIFEST_CSV, index=False)
    emit(f"wrote {C.MANIFEST_CSV}")

    os.makedirs(C.DL_LOGS_DIR, exist_ok=True)
    lpath = os.path.join(C.DL_LOGS_DIR, "0.3_manifest.txt")
    with open(lpath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    emit(f"wrote {lpath}")
    emit("PASS")

if __name__ == "__main__":
    main()
