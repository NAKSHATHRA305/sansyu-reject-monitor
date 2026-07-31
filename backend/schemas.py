from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, List, Dict


class MachineBase(BaseModel):
    name: str
    line_number: str
    location: str
    process_type: str


class MachineCreate(MachineBase):
    pass


class MachineOut(MachineBase):
    id: int

    class Config:
        from_attributes = True


class DefectCategoryBase(BaseModel):
    name: str
    severity_weight: float = 1.0


class DefectCategoryCreate(DefectCategoryBase):
    pass


class DefectCategoryOut(DefectCategoryBase):
    id: int

    class Config:
        from_attributes = True


class ProductionRunCreate(BaseModel):
    machine_id: int
    shift: str
    operator_name: str
    product_name: str
    material_batch: str
    run_date: date
    units_produced: int
    units_rejected: int
    defect_counts: Dict[int, int] = {}   # {defect_category_id: count}


class ProductionRunOut(BaseModel):
    id: int
    machine_id: int
    shift: str
    operator_name: str
    product_name: str
    material_batch: str
    run_date: date
    units_produced: int
    units_rejected: int
    reject_rate: float
    risk_score: float
    risk_level: str
    ml_risk_score: Optional[float] = None
    ml_risk_level: Optional[str] = None
    auto_generated: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class DashboardSummary(BaseModel):
    total_units_produced: int
    total_units_rejected: int
    overall_reject_rate: float
    high_risk_runs: int
    medium_risk_runs: int
    low_risk_runs: int
