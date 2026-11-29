"""5.1 - Unit tests for build_pipeline().

Verifies structural correctness at construction, fit, and GridSearchCV
integration, without consuming real data or the persisted 3.1 joblib.

Run: python -m pytest src/test_pipeline.py -v
"""
import sys
from pathlib import Path
import numpy as np
import pytest
from sklearn.dummy import DummyClassifier
from sklearn.svm import SVC
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GridSearchCV, StratifiedKFold

sys.path.insert(0, str(Path(__file__).parent))
from pipeline import build_pipeline, FEATURE_STEP_NAME, CLASSIFIER_STEP_NAME


# --- shared fixtures ---------------------------------------------------

@pytest.fixture
def small_xy():
    """Tiny synthetic dataset. 30 rows, 3 features, 3 classes."""
    rng = np.random.default_rng(0)
    X = rng.normal(size=(30, 3))
    y = rng.integers(1, 4, size=30)   # labels 1..3
    return X, y


@pytest.fixture
def dummy_pipe():
    """Pipeline around a DummyClassifier - no real classifier needed."""
    return build_pipeline(DummyClassifier(strategy="most_frequent"))


# --- structural tests (construction) -----------------------------------

def test_pipeline_is_sklearn_pipeline(dummy_pipe):
    assert isinstance(dummy_pipe, Pipeline)


def test_pipeline_has_two_steps(dummy_pipe):
    assert len(dummy_pipe.steps) == 2


def test_step_order_is_scaler_then_clf(dummy_pipe):
    names = [name for name, _ in dummy_pipe.steps]
    assert names == [FEATURE_STEP_NAME, CLASSIFIER_STEP_NAME]


def test_step_names_are_scaler_and_clf(dummy_pipe):
    assert FEATURE_STEP_NAME == "scaler"
    assert CLASSIFIER_STEP_NAME == "clf"


def test_step_types(dummy_pipe):
    assert isinstance(dummy_pipe.steps[0][1], StandardScaler)
    assert isinstance(dummy_pipe.steps[1][1], DummyClassifier)


def test_scaler_is_unfitted_on_construction(dummy_pipe):
    scaler = dummy_pipe.steps[0][1]
    # Unfitted StandardScaler has no mean_ attribute
    assert not hasattr(scaler, "mean_")


def test_classifier_is_unfitted_on_construction(dummy_pipe):
    clf = dummy_pipe.steps[1][1]
    # Unfitted DummyClassifier has no classes_ attribute
    assert not hasattr(clf, "classes_")


# --- fit semantics -----------------------------------------------------

def test_fit_trains_scaler(dummy_pipe, small_xy):
    X, y = small_xy
    dummy_pipe.fit(X, y)
    scaler = dummy_pipe.steps[0][1]
    assert hasattr(scaler, "mean_")
    assert scaler.mean_.shape == (3,)


def test_fit_outputs_labels_in_training_classes(dummy_pipe, small_xy):
    X, y = small_xy
    dummy_pipe.fit(X, y)
    preds = dummy_pipe.predict(X)
    assert set(preds).issubset(set(y))


def test_predict_proba_sums_to_one(dummy_pipe, small_xy):
    X, y = small_xy
    dummy_pipe.fit(X, y)
    proba = dummy_pipe.predict_proba(X)
    assert proba.shape == (30, 3)
    np.testing.assert_allclose(proba.sum(axis=1), 1.0, atol=1e-9)


# --- GridSearchCV compatibility ---------------------------------------

def test_grid_search_accepts_clf_prefixed_params(small_xy):
    X, y = small_xy
    pipe = build_pipeline(SVC(kernel="rbf"))
    param_grid = {"clf__C": [1, 10]}
    skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    gs = GridSearchCV(pipe, param_grid, cv=skf, refit=False,
                      scoring="accuracy")
    gs.fit(X, y)   # must not raise
    assert "clf__C" in gs.cv_results_["params"][0]
    assert len(gs.cv_results_["params"]) == 2


def test_grid_search_accepts_scaler_prefixed_params(small_xy):
    X, y = small_xy
    pipe = build_pipeline(SVC(kernel="rbf"))
    param_grid = {"scaler__with_mean": [True, False], "clf__C": [1]}
    skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    gs = GridSearchCV(pipe, param_grid, cv=skf, refit=False,
                      scoring="accuracy")
    gs.fit(X, y)   # must not raise
    assert len(gs.cv_results_["params"]) == 2


# --- refit semantics (fixture reuse safety) ----------------------------

def test_refit_produces_different_scaler_state(small_xy):
    X, y = small_xy
    pipe = build_pipeline(DummyClassifier(strategy="most_frequent"))
    pipe.fit(X, y)
    mean_after_first = pipe.steps[0][1].mean_.copy()

    # Refit on a shifted X
    X_shifted = X + 100.0
    pipe.fit(X_shifted, y)
    mean_after_second = pipe.steps[0][1].mean_

    assert not np.allclose(mean_after_first, mean_after_second), \
        "scaler did not refit on second fit()"