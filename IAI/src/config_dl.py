"""0.2/0.4 - DL configuration constants. Single log dir: DL_LOGS_DIR."""
import os

DATA_ROOT = r"D:\HAN\Semester 7 Minor\billiards-game-clips\IAI"
REPO_ROOT = r"D:\HAN\Semester 7 Minor\HAN-S7Minor-EmbeddedVision-AI\IAI"

DL_ROOT         = os.path.join(DATA_ROOT, "DL")
MANIFEST_DIR    = os.path.join(DL_ROOT, "manifest")
MANIFEST_CSV    = os.path.join(MANIFEST_DIR, "DL_manifest.csv")
DL_MODELS_DIR   = os.path.join(DL_ROOT, "models")
DL_FIG_DIR      = os.path.join(DL_ROOT, "figures")
AUG_PREVIEW_DIR = os.path.join(DL_FIG_DIR, "aug_preview")
DL_LOGS_DIR     = os.path.join(DL_ROOT, "log-devTracker3")   # single log dir

CROP_ROOT         = os.path.join(DATA_ROOT, "unsorted_png")
SPLITS_CSV        = os.path.join(DATA_ROOT, "splits.csv")
DATASET_CLEAN_CSV = os.path.join(DATA_ROOT, "dataset_clean.csv")

IMG_SIZE_CUSTOM   = 64
IMG_SIZE_TRANSFER = 96
CHANNELS          = 3
N_CLASSES         = 15
CLASS_IDS         = list(range(1, 16))
SEED              = 42

ROLES      = ("train", "val", "test")
TRAIN_ROLE, VAL_ROLE, TEST_ROLE = "train", "val", "test"

AUG_ROTATION_DEG      = 10
AUG_SCALE_MIN         = 0.85
AUG_SCALE_MAX         = 1.15
AUG_TRANSLATE_PCT     = 0.08
AUG_BRIGHTNESS        = 0.15
AUG_CONTRAST_MIN      = 0.85
AUG_CONTRAST_MAX      = 1.15
AUG_NOISE_SIGMA       = 3.0
AUG_BASE_FACTOR       = 3
AUG_THIN_CLASS_MIN    = 10
AUG_THIN_CLASS_TARGET = 30
AUG_MAX_TRAIN_TOTAL   = 1500

ML_TEST_MACRO_F1 = 0.2607
ML_SMART_TARGET  = 0.50

DL_DIRS = (DL_ROOT, MANIFEST_DIR, DL_MODELS_DIR, DL_FIG_DIR,
           AUG_PREVIEW_DIR, DL_LOGS_DIR)

def ensure_dirs():
    for d in DL_DIRS:
        os.makedirs(d, exist_ok=True)




