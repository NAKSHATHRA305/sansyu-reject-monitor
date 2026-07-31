"""
ML Risk Model
-------------
A trained classifier that predicts risk_level from the exact same 4
signals risk_engine.py combines with hand-set weights:

    reject_rate_signal, severity_signal, shift_signal, machine_history_signal

This is deliberately built on the same feature space as the rule-based
engine (not a different set of inputs), so the comparison between the two
is fair and explainable: "does a model trained on real production data
roughly agree with, or improve on, the hand-set weights?"

train_and_save() is run offline (see train_risk_model.py). predict() is
called at request time from main.py, loading the saved model once.
"""

import os
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

MODEL_PATH = os.path.join(os.path.dirname(__file__), "risk_model.joblib")

FEATURE_NAMES = ["reject_rate_signal", "severity_signal", "shift_signal", "machine_history_signal"]

_model_cache = None


def train_and_save(X, y, feature_names=FEATURE_NAMES):
    """X: list of [reject_rate_signal, severity_signal, shift_signal, machine_history_signal]
       y: list of risk_level strings ('LOW'/'MEDIUM'/'HIGH')"""
    X = np.array(X)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42, class_weight="balanced")
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, zero_division=0)

    joblib.dump({"model": clf, "feature_names": feature_names}, MODEL_PATH)

    return {
        "accuracy": accuracy,
        "report": report,
        "feature_importances": dict(zip(feature_names, clf.feature_importances_.tolist())),
        "n_train": len(X_train),
        "n_test": len(X_test),
    }


def _load_model():
    global _model_cache
    if _model_cache is None:
        if not os.path.exists(MODEL_PATH):
            return None
        _model_cache = joblib.load(MODEL_PATH)
    return _model_cache


def is_available():
    return os.path.exists(MODEL_PATH)


def predict(signals: dict):
    """signals: dict with reject_rate_signal, severity_signal, shift_signal, machine_history_signal
       Returns None if no trained model is available yet."""
    bundle = _load_model()
    if bundle is None:
        return None

    clf = bundle["model"]
    feature_names = bundle["feature_names"]
    x = np.array([[signals[name] for name in feature_names]])

    proba = clf.predict_proba(x)[0]
    classes = clf.classes_
    class_proba = dict(zip(classes, proba.tolist()))

    # expected-value score: LOW=0, MEDIUM=50, HIGH=100, weighted by predicted probability
    level_score_map = {"LOW": 0, "MEDIUM": 50, "HIGH": 100}
    expected_score = sum(level_score_map.get(cls, 0) * p for cls, p in class_proba.items())

    predicted_level = clf.predict(x)[0]

    return {
        "ml_risk_level": predicted_level,
        "ml_risk_score": round(expected_score, 1),
        "class_probabilities": {k: round(v, 3) for k, v in class_proba.items()},
    }
