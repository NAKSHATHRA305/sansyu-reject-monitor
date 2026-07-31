"""
Auto-Ingest Simulator
----------------------
Mimics machine PLCs/sensors automatically reporting production counts,
instead of a human typing them into a form. Runs as a background thread;
each tick creates one ProductionRun the same way a real IoT integration
would (a machine controller POSTing to the same /production-runs logic),
scored by both the rule-based engine and the ML model.

This is a simulation, not real hardware — framed honestly as a stand-in
for what a real machine-integration layer would do, using the same
scoring pipeline either way would use.
"""

import random
import threading
import time
from datetime import date

from database import SessionLocal
import models
import risk_engine
import ml_risk_model

OPERATORS = ["Tanaka", "Suzuki", "Sato", "Kobayashi", "Yamamoto", "Ito", "Nakamura"]
PRODUCTS = ["Auto Switch Housing", "Endoscope Handle Grip", "Heated Tobacco Cartridge",
            "Printer Gear Set", "Industrial Sensor Cover"]
SHIFTS = ["Morning", "Afternoon", "Night"]

_thread = None
_stop_event = threading.Event()
_lock = threading.Lock()
_last_entries = []  # small in-memory ring buffer for the live feed panel
_MAX_ENTRIES = 15


def _generate_one_run(db):
    machines = db.query(models.Machine).all()
    defect_categories = db.query(models.DefectCategory).all()
    if not machines:
        return None

    machine = random.choice(machines)
    shift = random.choice(SHIFTS)
    units_produced = random.randint(600, 2000)

    # ~15% chance of a "bad event" - simulates a real anomaly for the demo to catch
    is_bad_event = random.random() < 0.15
    if is_bad_event:
        base_rate = random.uniform(0.06, 0.16)
    else:
        base_rate = random.uniform(0.005, 0.025)

    units_rejected = min(units_produced, max(0, int(units_produced * base_rate)))

    defect_counts = {}
    if units_rejected > 0 and defect_categories:
        if is_bad_event:
            # bias toward higher-severity categories during a bad event
            weighted = sorted(defect_categories, key=lambda c: -c.severity_weight)[:3]
            cat = random.choice(weighted)
        else:
            cat = random.choice(defect_categories)
        defect_counts[cat.id] = units_rejected

    run_date = date.today()

    result = risk_engine.score_run(
        db=db, units_produced=units_produced, units_rejected=units_rejected,
        shift=shift, machine_id=machine.id, run_date=run_date, defect_counts=defect_counts,
    )
    ml_result = ml_risk_model.predict(result["signals"]) if ml_risk_model.is_available() else None

    run = models.ProductionRun(
        machine_id=machine.id, shift=shift,
        operator_name=random.choice(OPERATORS), product_name=random.choice(PRODUCTS),
        material_batch=f"AUTO-{run_date.strftime('%y%m%d')}-{random.randint(100,999)}",
        run_date=run_date, units_produced=units_produced, units_rejected=units_rejected,
        reject_rate=result["reject_rate"], risk_score=result["risk_score"], risk_level=result["risk_level"],
        ml_risk_score=ml_result["ml_risk_score"] if ml_result else None,
        ml_risk_level=ml_result["ml_risk_level"] if ml_result else None,
        auto_generated=True,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    for cat_id, count in defect_counts.items():
        db.add(models.DefectDetail(production_run_id=run.id, defect_category_id=cat_id, count=count))
    db.commit()

    return {
        "id": run.id, "machine": machine.name, "shift": shift,
        "units_produced": units_produced, "units_rejected": units_rejected,
        "reject_rate": result["reject_rate"], "risk_level": result["risk_level"],
        "ml_risk_level": ml_result["ml_risk_level"] if ml_result else None,
    }


def _loop(interval_seconds):
    while not _stop_event.is_set():
        db = SessionLocal()
        try:
            entry = _generate_one_run(db)
            if entry:
                with _lock:
                    _last_entries.insert(0, entry)
                    del _last_entries[_MAX_ENTRIES:]
        except Exception as e:
            print(f"[auto_feed] error: {e}")
        finally:
            db.close()
        _stop_event.wait(interval_seconds)


def start(interval_seconds=5):
    global _thread
    if _thread and _thread.is_alive():
        return False  # already running
    _stop_event.clear()
    _thread = threading.Thread(target=_loop, args=(interval_seconds,), daemon=True)
    _thread.start()
    return True


def stop():
    global _thread
    if not _thread or not _thread.is_alive():
        return False
    _stop_event.set()
    _thread.join(timeout=2)
    return True


def is_running():
    return _thread is not None and _thread.is_alive()


def get_recent_entries():
    with _lock:
        return list(_last_entries)
