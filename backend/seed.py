"""
Seeds the DB with realistic-looking data for a precision plastic molder
like Sansyu: machines across two sites, common injection-molding defect
categories, and ~45 days of production run history with some deliberately
injected "bad patches" so the risk engine has something to flag.
"""

import random
from datetime import date, timedelta

from database import SessionLocal, engine, Base
import models
import risk_engine

random.seed(42)

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# ---------- Machines ----------
machines_data = [
    {"name": "IMM-01", "line_number": "Line 1", "location": "Takahama", "process_type": "Ultra-small precision injection"},
    {"name": "IMM-02", "line_number": "Line 1", "location": "Takahama", "process_type": "High precision plastic gears"},
    {"name": "IMM-03", "line_number": "Line 2", "location": "Takahama", "process_type": "Ultra-thin wall injection"},
    {"name": "IMM-04", "line_number": "Line 2", "location": "Handa", "process_type": "Overmolding of dissimilar materials"},
    {"name": "IMM-05", "line_number": "Line 3", "location": "Handa", "process_type": "Silicone overmolding"},
    {"name": "IMM-06", "line_number": "Line 3", "location": "Handa", "process_type": "Multi direction coring"},
]
machines = []
for m in machines_data:
    obj = models.Machine(**m)
    db.add(obj)
    machines.append(obj)
db.commit()
for m in machines:
    db.refresh(m)

# ---------- Defect categories ----------
defect_data = [
    {"name": "Short Mold", "severity_weight": 2.0},
    {"name": "Flash", "severity_weight": 1.2},
    {"name": "Warpage", "severity_weight": 2.2},
    {"name": "Sink Mark", "severity_weight": 1.5},
    {"name": "Discoloration", "severity_weight": 1.0},
    {"name": "Dimension Out of Spec", "severity_weight": 3.0},
    {"name": "Weld Line", "severity_weight": 1.3},
    {"name": "Contamination", "severity_weight": 2.5},
]
defects = []
for d in defect_data:
    obj = models.DefectCategory(**d)
    db.add(obj)
    defects.append(obj)
db.commit()
for d in defects:
    db.refresh(d)

# ---------- Production runs ----------
products = ["Auto Switch Housing", "Endoscope Handle Grip", "Heated Tobacco Cartridge",
            "Printer Gear Set", "Industrial Sensor Cover"]
operators = ["Tanaka", "Suzuki", "Sato", "Kobayashi", "Yamamoto", "Ito", "Nakamura"]
shifts = ["Morning", "Afternoon", "Night"]

start = date.today() - timedelta(days=45)

# machines that get a deliberate "bad patch" so dashboard/anomaly detection has signal
bad_patch_machine_name = machines[3].name  # IMM-04
bad_patch_machine = machines[3]
bad_patch_start = start + timedelta(days=30)
bad_patch_end = bad_patch_start + timedelta(days=6)

run_count = 0
for day_offset in range(45):
    current_date = start + timedelta(days=day_offset)
    for machine in machines:
        # not every machine runs every shift every day
        for shift in shifts:
            if random.random() < 0.15:
                continue  # machine idle this shift

            units_produced = random.randint(800, 2500)

            in_bad_patch = (machine.id == bad_patch_machine.id
                             and bad_patch_start <= current_date <= bad_patch_end)

            if in_bad_patch:
                base_rate = random.uniform(0.07, 0.13)
            else:
                base_rate = random.uniform(0.005, 0.03)

            units_rejected = max(0, int(units_produced * base_rate + random.gauss(0, units_produced * 0.003)))
            units_rejected = min(units_rejected, units_produced)

            # distribute rejects across 1-3 defect categories
            defect_counts = {}
            if units_rejected > 0:
                num_cats = random.randint(1, 3)
                chosen = random.sample(defects, num_cats)
                remaining = units_rejected
                for i, cat in enumerate(chosen):
                    if i == len(chosen) - 1:
                        cnt = remaining
                    else:
                        cnt = random.randint(0, remaining)
                    defect_counts[cat.id] = cnt
                    remaining -= cnt

            result = risk_engine.score_run(
                db=db,
                units_produced=units_produced,
                units_rejected=units_rejected,
                shift=shift,
                machine_id=machine.id,
                run_date=current_date,
                defect_counts=defect_counts,
            )

            run = models.ProductionRun(
                machine_id=machine.id,
                shift=shift,
                operator_name=random.choice(operators),
                product_name=random.choice(products),
                material_batch=f"B{current_date.strftime('%y%m%d')}-{random.randint(1,4)}",
                run_date=current_date,
                units_produced=units_produced,
                units_rejected=units_rejected,
                reject_rate=result["reject_rate"],
                risk_score=result["risk_score"],
                risk_level=result["risk_level"],
            )
            db.add(run)
            db.commit()
            db.refresh(run)

            for cat_id, cnt in defect_counts.items():
                if cnt > 0:
                    db.add(models.DefectDetail(
                        production_run_id=run.id,
                        defect_category_id=cat_id,
                        count=cnt,
                    ))
            db.commit()
            run_count += 1

db.close()
print(f"Seeded {len(machines)} machines, {len(defects)} defect categories, {run_count} production runs.")
print(f"Bad patch injected on {bad_patch_machine_name} from {bad_patch_start} to {bad_patch_end}.")
