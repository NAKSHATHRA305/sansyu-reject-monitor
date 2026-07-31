"""
Smart Alarm
-----------
Turns a HIGH risk_level label into an actionable projection:
"Machine X is running at Y% reject rate. Based on its typical shift
output, continuing at this rate would produce ~M additional defective
units versus baseline before the shift ends. Recommend stopping for
inspection."

The projection is derived from the machine's own historical data already
in the DB, not a hardcoded constant:

  avg_units_per_run  = this machine's historical average units logged per
                        shift record (a proxy for "typical shift output",
                        since each ProductionRun row represents one
                        machine's one shift, not a sub-shift cycle count -
                        the data doesn't have finer-grained cycle data, so
                        the alarm deliberately doesn't claim it does)
  projected_defects   = avg_units_per_run * excess_reject_rate

excess_reject_rate is how far above the 2% baseline this run is running -
the same baseline risk_engine.py uses, so the alarm stays consistent with
the rest of the scoring.
"""

from sqlalchemy import func
import models
import risk_engine


def _avg_units_per_run(db, machine_id):
    avg = (
        db.query(func.avg(models.ProductionRun.units_produced))
        .filter(models.ProductionRun.machine_id == machine_id)
        .scalar()
    )
    return avg or 0


def generate_alarm(db, run: models.ProductionRun, machine_name: str):
    """Returns an alarm dict for a HIGH-risk run, or None if the run isn't
    HIGH risk or there's not enough history to project from."""
    if run.risk_level != "HIGH":
        return None

    excess_rate = max(0.0, run.reject_rate - risk_engine.BASELINE_REJECT_RATE)
    if excess_rate <= 0:
        return None

    avg_units = _avg_units_per_run(db, run.machine_id)
    projected_defects = round(avg_units * excess_rate)

    message = (
        f"{machine_name} is running at {run.reject_rate:.1%} reject rate "
        f"(baseline {risk_engine.BASELINE_REJECT_RATE:.0%}) on the {run.shift} shift. "
        f"Based on its typical shift output of ~{round(avg_units)} units, continuing at "
        f"this rate would produce ~{projected_defects} additional defective units "
        f"versus baseline before the shift ends. Recommend stopping for inspection."
    )

    return {
        "run_id": run.id,
        "machine": machine_name,
        "shift": run.shift,
        "reject_rate": run.reject_rate,
        "risk_score": run.risk_score,
        "projected_defects": projected_defects,
        "typical_shift_output": round(avg_units),
        "message": message,
    }


def get_active_alarms(db):
    """Latest HIGH-risk run per machine, turned into an alarm each."""
    high_runs = (
        db.query(models.ProductionRun)
        .filter(models.ProductionRun.risk_level == "HIGH")
        .order_by(models.ProductionRun.created_at.desc())
        .all()
    )

    seen_machines = set()
    alarms = []
    for run in high_runs:
        if run.machine_id in seen_machines:
            continue
        seen_machines.add(run.machine_id)

        machine = db.query(models.Machine).filter(models.Machine.id == run.machine_id).first()
        alarm = generate_alarm(db, run, machine.name if machine else f"Machine #{run.machine_id}")
        if alarm:
            alarms.append(alarm)

    return alarms
