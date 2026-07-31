from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import date

import os
from fastapi.responses import FileResponse
import models
import schemas
import risk_engine
import report_generator
import ml_risk_model
import auto_feed
import smart_alarm
import shift_coach
from database import engine, get_db, Base

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sansyu Reject Rate Monitor", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Machines ----------

@app.post("/machines", response_model=schemas.MachineOut)
def create_machine(machine: schemas.MachineCreate, db: Session = Depends(get_db)):
    db_machine = models.Machine(**machine.model_dump())
    db.add(db_machine)
    db.commit()
    db.refresh(db_machine)
    return db_machine


@app.get("/machines", response_model=List[schemas.MachineOut])
def list_machines(db: Session = Depends(get_db)):
    return db.query(models.Machine).all()


# ---------- Defect Categories ----------

@app.post("/defect-categories", response_model=schemas.DefectCategoryOut)
def create_defect_category(cat: schemas.DefectCategoryCreate, db: Session = Depends(get_db)):
    db_cat = models.DefectCategory(**cat.model_dump())
    db.add(db_cat)
    db.commit()
    db.refresh(db_cat)
    return db_cat


@app.get("/defect-categories", response_model=List[schemas.DefectCategoryOut])
def list_defect_categories(db: Session = Depends(get_db)):
    return db.query(models.DefectCategory).all()


# ---------- Production Runs ----------

@app.post("/production-runs", response_model=schemas.ProductionRunOut)
def create_production_run(run: schemas.ProductionRunCreate, db: Session = Depends(get_db)):
    machine = db.query(models.Machine).filter(models.Machine.id == run.machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    result = risk_engine.score_run(
        db=db,
        units_produced=run.units_produced,
        units_rejected=run.units_rejected,
        shift=run.shift,
        machine_id=run.machine_id,
        run_date=run.run_date,
        defect_counts=run.defect_counts,
    )

    ml_result = ml_risk_model.predict(result["signals"]) if ml_risk_model.is_available() else None

    db_run = models.ProductionRun(
        machine_id=run.machine_id,
        shift=run.shift,
        operator_name=run.operator_name,
        product_name=run.product_name,
        material_batch=run.material_batch,
        run_date=run.run_date,
        units_produced=run.units_produced,
        units_rejected=run.units_rejected,
        reject_rate=result["reject_rate"],
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        ml_risk_score=ml_result["ml_risk_score"] if ml_result else None,
        ml_risk_level=ml_result["ml_risk_level"] if ml_result else None,
    )
    db.add(db_run)
    db.commit()
    db.refresh(db_run)

    for cat_id, count in run.defect_counts.items():
        db.add(models.DefectDetail(
            production_run_id=db_run.id,
            defect_category_id=cat_id,
            count=count,
        ))
    db.commit()

    return db_run


@app.get("/production-runs", response_model=List[schemas.ProductionRunOut])
def list_production_runs(
    machine_id: Optional[int] = None,
    shift: Optional[str] = None,
    risk_level: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    q = db.query(models.ProductionRun)
    if machine_id:
        q = q.filter(models.ProductionRun.machine_id == machine_id)
    if shift:
        q = q.filter(models.ProductionRun.shift == shift)
    if risk_level:
        q = q.filter(models.ProductionRun.risk_level == risk_level)
    if start_date:
        q = q.filter(models.ProductionRun.run_date >= start_date)
    if end_date:
        q = q.filter(models.ProductionRun.run_date <= end_date)
    return q.order_by(models.ProductionRun.run_date.desc()).all()


# ---------- Dashboard / Analytics ----------

@app.get("/dashboard/summary", response_model=schemas.DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db)):
    total_produced = db.query(func.sum(models.ProductionRun.units_produced)).scalar() or 0
    total_rejected = db.query(func.sum(models.ProductionRun.units_rejected)).scalar() or 0
    overall_rate = (total_rejected / total_produced) if total_produced else 0.0

    high = db.query(models.ProductionRun).filter(models.ProductionRun.risk_level == "HIGH").count()
    medium = db.query(models.ProductionRun).filter(models.ProductionRun.risk_level == "MEDIUM").count()
    low = db.query(models.ProductionRun).filter(models.ProductionRun.risk_level == "LOW").count()

    return schemas.DashboardSummary(
        total_units_produced=total_produced,
        total_units_rejected=total_rejected,
        overall_reject_rate=round(overall_rate, 4),
        high_risk_runs=high,
        medium_risk_runs=medium,
        low_risk_runs=low,
    )


@app.get("/dashboard/by-machine")
def reject_rate_by_machine(db: Session = Depends(get_db)):
    rows = (
        db.query(
            models.Machine.name,
            func.sum(models.ProductionRun.units_produced).label("produced"),
            func.sum(models.ProductionRun.units_rejected).label("rejected"),
        )
        .join(models.ProductionRun, models.ProductionRun.machine_id == models.Machine.id)
        .group_by(models.Machine.name)
        .all()
    )
    return [
        {
            "machine": r.name,
            "units_produced": r.produced,
            "units_rejected": r.rejected,
            "reject_rate": round(r.rejected / r.produced, 4) if r.produced else 0,
        }
        for r in rows
    ]


@app.get("/dashboard/by-shift")
def reject_rate_by_shift(db: Session = Depends(get_db)):
    rows = (
        db.query(
            models.ProductionRun.shift,
            func.sum(models.ProductionRun.units_produced).label("produced"),
            func.sum(models.ProductionRun.units_rejected).label("rejected"),
        )
        .group_by(models.ProductionRun.shift)
        .all()
    )
    return [
        {
            "shift": r.shift,
            "units_produced": r.produced,
            "units_rejected": r.rejected,
            "reject_rate": round(r.rejected / r.produced, 4) if r.produced else 0,
        }
        for r in rows
    ]


@app.get("/dashboard/trend")
def reject_rate_trend(db: Session = Depends(get_db)):
    rows = (
        db.query(
            models.ProductionRun.run_date,
            func.sum(models.ProductionRun.units_produced).label("produced"),
            func.sum(models.ProductionRun.units_rejected).label("rejected"),
        )
        .group_by(models.ProductionRun.run_date)
        .order_by(models.ProductionRun.run_date)
        .all()
    )
    return [
        {
            "date": str(r.run_date),
            "units_produced": r.produced,
            "units_rejected": r.rejected,
            "reject_rate": round(r.rejected / r.produced, 4) if r.produced else 0,
        }
        for r in rows
    ]


@app.get("/dashboard/defect-breakdown")
def defect_breakdown(db: Session = Depends(get_db)):
    rows = (
        db.query(
            models.DefectCategory.name,
            func.sum(models.DefectDetail.count).label("total_count"),
        )
        .join(models.DefectDetail, models.DefectDetail.defect_category_id == models.DefectCategory.id)
        .group_by(models.DefectCategory.name)
        .order_by(func.sum(models.DefectDetail.count).desc())
        .all()
    )
    return [{"defect_type": r.name, "count": r.total_count} for r in rows]


@app.delete("/production-runs/{run_id}")
def delete_production_run(run_id: int, db: Session = Depends(get_db)):
    run = db.query(models.ProductionRun).filter(models.ProductionRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Production run not found")

    db.query(models.DefectDetail).filter(models.DefectDetail.production_run_id == run_id).delete()
    db.delete(run)
    db.commit()
    return {"status": "deleted", "id": run_id}


@app.get("/reports/export")
def export_report():
    """Generates the Excel report from current DB data and returns the file."""
    output_path = os.path.join(os.path.dirname(__file__), "reject_rate_report.xlsx")
    report_generator.build_report(output_path)
    return FileResponse(
        path=output_path,
        filename="Sansyu_Reject_Rate_Report.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.post("/simulate/start")
def start_simulation(interval_seconds: int = 5):
    started = auto_feed.start(interval_seconds=interval_seconds)
    return {"status": "started" if started else "already_running", "interval_seconds": interval_seconds}


@app.post("/simulate/stop")
def stop_simulation():
    stopped = auto_feed.stop()
    return {"status": "stopped" if stopped else "was_not_running"}


@app.get("/simulate/status")
def simulation_status():
    return {"running": auto_feed.is_running(), "recent_entries": auto_feed.get_recent_entries()}


@app.get("/alerts/active")
def active_alarms(db: Session = Depends(get_db)):
    return smart_alarm.get_active_alarms(db)


@app.get("/coach/today")
def shift_coach_advice(db: Session = Depends(get_db)):
    return shift_coach.get_today_advice(db)


@app.get("/")
def root():
    return {"status": "ok", "service": "Sansyu Reject Rate Monitor API"}
