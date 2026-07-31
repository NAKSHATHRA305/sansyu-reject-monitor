"""
AI Shift Coach
--------------
Before a shift starts, look at each machine's most frequent defect type
over a recent window and surface a targeted inspection tip - proactive,
not just reporting what already went wrong.

This is a rule-based lookup (defect category -> known root cause), not a
trained model. Framed honestly: it's domain knowledge (standard injection
molding troubleshooting), not something learned from data. A real next
step would be learning the mapping from actual repair-log outcomes.

The "recent window" is anchored to the latest run_date actually in the
DB, not the real wall-clock date - so this still works sensibly on a demo
machine that isn't re-seeded the same day it's presented.
"""

from datetime import timedelta
from sqlalchemy import func
import models

LOOKBACK_DAYS = 14

# Defect category -> (likely root cause, inspection tip). Standard
# injection-molding troubleshooting knowledge, not fabricated.
DEFECT_TIPS = {
    "Short Mold": "Check nozzle and barrel temperature — low injection pressure or temperature suspected.",
    "Flash": "Check clamping force and mold parting line — excess pressure or a worn mold suspected.",
    "Warpage": "Inspect ejector pins and cooling channels — uneven cooling suspected.",
    "Sink Mark": "Check packing pressure and cooling time — insufficient packing suspected.",
    "Weld Line": "Check melt temperature and venting — low melt temperature suspected.",
    "Contamination": "Check material handling and purging routine.",
    "Discoloration": "Check barrel temperature and material residence time — possible material degradation.",
    "Dimension Out of Spec": "Check mold calibration and shot size settings.",
}

DEFAULT_TIP = "Follow standard start-of-shift checklist — no dominant recent defect pattern to flag."


def get_today_advice(db):
    reference_date = db.query(func.max(models.ProductionRun.run_date)).scalar()
    if reference_date is None:
        return []

    window_start = reference_date - timedelta(days=LOOKBACK_DAYS)
    machines = db.query(models.Machine).order_by(models.Machine.name).all()

    advice = []
    for machine in machines:
        rows = (
            db.query(models.DefectCategory.name, func.sum(models.DefectDetail.count).label("total"))
            .join(models.DefectDetail, models.DefectDetail.defect_category_id == models.DefectCategory.id)
            .join(models.ProductionRun, models.ProductionRun.id == models.DefectDetail.production_run_id)
            .filter(
                models.ProductionRun.machine_id == machine.id,
                models.ProductionRun.run_date >= window_start,
                models.ProductionRun.run_date <= reference_date,
            )
            .group_by(models.DefectCategory.name)
            .order_by(func.sum(models.DefectDetail.count).desc())
            .all()
        )

        if rows:
            top_defect, total_units = rows[0]
            tip = DEFECT_TIPS.get(top_defect, DEFAULT_TIP)
            has_pattern = True
        else:
            top_defect, total_units = None, 0
            tip = DEFAULT_TIP
            has_pattern = False

        advice.append({
            "machine": machine.name,
            "top_defect": top_defect,
            "recent_defect_units": int(total_units),
            "tip": tip,
            "has_pattern": has_pattern,
            "window_days": LOOKBACK_DAYS,
        })

    return advice
