"""
Trains the ML risk classifier from whatever production run data is
currently in the DB (the seeded history + anything logged since).
Run this after seeding, and again any time you want the model to pick up
new logged data: `python train_risk_model.py`
"""

from database import SessionLocal
import models
import risk_engine
import ml_risk_model


def build_training_set():
    db = SessionLocal()
    runs = db.query(models.ProductionRun).order_by(models.ProductionRun.run_date).all()

    X, y = [], []
    for run in runs:
        defect_rows = (
            db.query(models.DefectDetail)
            .filter(models.DefectDetail.production_run_id == run.id)
            .all()
        )
        defect_counts = {d.defect_category_id: d.count for d in defect_rows}

        reject_rate_signal = risk_engine._normalize(
            run.reject_rate, risk_engine.BASELINE_REJECT_RATE, risk_engine.CRITICAL_REJECT_RATE
        )
        severity_signal = risk_engine.compute_severity_signal(db, defect_counts)
        shift_signal = risk_engine._normalize(
            risk_engine.SHIFT_RISK_MULTIPLIER.get(run.shift, 1.0), 0.9, 1.2
        )
        machine_history_signal = risk_engine.compute_machine_history_signal(
            db, run.machine_id, run.run_date
        )

        X.append([reject_rate_signal, severity_signal, shift_signal, machine_history_signal])
        y.append(run.risk_level)

    db.close()
    return X, y


if __name__ == "__main__":
    X, y = build_training_set()
    print(f"Built {len(X)} training examples.")

    from collections import Counter
    print("Label distribution:", dict(Counter(y)))

    result = ml_risk_model.train_and_save(X, y)

    print(f"\nTest accuracy: {result['accuracy']:.3f} ({result['n_test']} held-out examples)")
    print("\nFeature importances (learned by the model):")
    for name, importance in sorted(result["feature_importances"].items(), key=lambda x: -x[1]):
        print(f"  {name:28s} {importance:.3f}")
    print("\nHand-set weights (rule-based engine), for comparison:")
    for name, weight in risk_engine.WEIGHTS.items():
        print(f"  {name:28s} {weight:.3f}")
    print("\nClassification report:")
    print(result["report"])
    print(f"Model saved to {ml_risk_model.MODEL_PATH}")
