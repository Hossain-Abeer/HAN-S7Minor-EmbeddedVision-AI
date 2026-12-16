"""0.4 - Cross-check ML artefacts against report claims. Verification only;
tee log is the frozen record. No separate baseline file."""
import sys, os, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config_dl as C
import pandas as pd

def approx(a, b, tol=1e-3):
    return abs(float(a) - float(b)) < tol

EXPECT = {
    "macro_f1": 0.2607, "accuracy": 0.3025, "n_zero_f1": 6,
    "smart_pass": False, "val_rf": 0.3425,
    "model": "rf", "params": {"max_depth":10,"min_samples_leaf":1,"n_estimators":300},
    "deploy_pass": 15, "deploy_fail": 0,
}

def main():
    ts = pd.read_csv(os.path.join(C.DATA_ROOT, "3.2-test_summary.csv"))
    print("== 3.2-test_summary.csv =="); print(ts.to_string(index=False))
    r = ts.iloc[0]
    print(f"raw macro_f1={float(r['macro_f1']):.6f} (report 0.2607)")
    print(f"raw accuracy={float(r['accuracy']):.6f} (report 0.3025)")
    assert approx(r["macro_f1"], EXPECT["macro_f1"])
    assert approx(r["accuracy"], EXPECT["accuracy"])
    assert int(r["n_zero_f1"]) == EXPECT["n_zero_f1"]
    assert bool(r["smart_pass"]) is EXPECT["smart_pass"]

    vs = pd.read_csv(os.path.join(C.DATA_ROOT, "val_summary.csv")).set_index("model")
    print("\n== val_summary.csv =="); print(vs.to_string(float_format=lambda v: f"{v:.4f}"))
    assert approx(vs.loc["rf","macro_f1"], EXPECT["val_rf"])

    sel = json.loads(Path(C.DATA_ROOT,"models","2.6_selected_model.json").read_text())
    print("\n== 2.6_selected_model.json =="); print(json.dumps(sel, indent=2))
    assert sel["model"] == EXPECT["model"]
    assert sel["params"] == EXPECT["params"]

    dr = pd.read_csv(os.path.join(C.DATA_ROOT,"4.4-deploy_results.csv"))
    print("\n== 4.4-deploy_results.csv =="); print(dr[["ID","Pass"]].to_string(index=False))
    assert int((dr["Pass"]=="PASS").sum()) == EXPECT["deploy_pass"]
    assert int((dr["Pass"]=="FAIL").sum()) == EXPECT["deploy_fail"]

    print("\nDL_LOGS_DIR   :", C.DL_LOGS_DIR)
    print("ML_TEST_MACRO_F1 :", C.ML_TEST_MACRO_F1)
    print("ML_SMART_TARGET  :", C.ML_SMART_TARGET)
    print("PASS")

if __name__ == "__main__":
    main()
