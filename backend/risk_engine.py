"""
Reject Risk Scoring Engine
---------------------------
Adapted from the weighted-signal risk scoring approach used in the
Zero Trust Cloud File Sharing project (device/location/time/velocity),
repointed here to manufacturing quality signals:

    reject_rate_signal   - how far this run's reject rate is above baseline
    severity_signal       - how severe the defects logged were
    shift_signal          - historical risk multiplier per shift
    machine_history_signal- whether this machine has been trending bad recently

score = sum(weight_i * signal_i), normalized to 0-100
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import timedelta
import models

# Signal weights (tunable) - mirrors the "weighted signals" design from Zero Trust
WEIGHTS = {
    "reject_rate": 0.45,
    "severity": 0.30,
    "shift": 0.10,
    "machine_history": 0.15,
}

# Baseline acceptable reject rate for this kind of precision molding.
# Sansyu's stated philosophy is "Zero rejects" - so baseline is set low.
BASELINE_REJECT_RATE = 0.02   # 2%
CRITICAL_REJECT_RATE = 0.08   # 8% -> signal maxes out here

SHIFT_RISK_MULTIPLIER = {
    "Morning": 0.9,
    "Afternoon": 1.0,
    "Night": 1.2,   # night shifts historically show higher variance
}


def _normalize(value, low, high):
    if high == low:
        return 0.0
    return max(0.0, min(1.0, (value - low) / (high - low)))


def compute_reject_rate(units_produced: int, units_rejected: int) -> float:
    if units_produced <= 0:
        return 0.0
    return units_rejected / units_produced


def compute_severity_signal(db: Session, defect_counts: dict) -> float:
    """defect_counts: {defect_category_id: count}"""
    if not defect_counts:
        return 0.0

    total_weighted = 0.0
    total_count = 0
    for cat_id, count in defect_counts.items():
        category = db.query(models.DefectCategory).filter(models.DefectCategory.id == cat_id).first()
        weight = category.severity_weight if category else 1.0
        total_weighted += weight * count
        total_count += count

    if total_count == 0:
        return 0.0

    avg_severity = total_weighted / total_count
    # severity_weight typically ranges 1.0 (minor) - 3.0 (critical)
    return _normalize(avg_severity, 1.0, 3.0)


def compute_machine_history_signal(db: Session, machine_id: int, run_date, lookback_days: int = 7) -> float:
    """Looks at this machine's average reject rate over the last N days."""
    start_date = run_date - timedelta(days=lookback_days)
    avg_rate = (
        db.query(func.avg(models.ProductionRun.reject_rate))
        .filter(
            models.ProductionRun.machine_id == machine_id,
            models.ProductionRun.run_date >= start_date,
            models.ProductionRun.run_date < run_date,
        )
        .scalar()
    )
    if avg_rate is None:
        return 0.0
    return _normalize(avg_rate, BASELINE_REJECT_RATE, CRITICAL_REJECT_RATE)


def score_run(db: Session, units_produced: int, units_rejected: int, shift: str,
              machine_id: int, run_date, defect_counts: dict):
    reject_rate = compute_reject_rate(units_produced, units_rejected)

    reject_rate_signal = _normalize(reject_rate, BASELINE_REJECT_RATE, CRITICAL_REJECT_RATE)
    severity_signal = compute_severity_signal(db, defect_counts)
    shift_signal = _normalize(SHIFT_RISK_MULTIPLIER.get(shift, 1.0), 0.9, 1.2)
    machine_history_signal = compute_machine_history_signal(db, machine_id, run_date)

    raw_score = (
        WEIGHTS["reject_rate"] * reject_rate_signal
        + WEIGHTS["severity"] * severity_signal
        + WEIGHTS["shift"] * shift_signal
        + WEIGHTS["machine_history"] * machine_history_signal
    )

    score_0_100 = round(raw_score * 100, 1)

    if score_0_100 >= 60:
        level = "HIGH"
    elif score_0_100 >= 30:
        level = "MEDIUM"
    else:
        level = "LOW"

    return {
        "reject_rate": round(reject_rate, 4),
        "risk_score": score_0_100,
        "risk_level": level,
        "signals": {
            "reject_rate_signal": round(reject_rate_signal, 3),
            "severity_signal": round(severity_signal, 3),
            "shift_signal": round(shift_signal, 3),
            "machine_history_signal": round(machine_history_signal, 3),
        },
    }
