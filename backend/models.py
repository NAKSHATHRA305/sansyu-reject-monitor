from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Machine(Base):
    __tablename__ = "machines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)          # e.g. "IMM-04"
    line_number = Column(String)                              # e.g. "Line 3"
    location = Column(String)                                 # "Takahama" / "Handa"
    process_type = Column(String)                             # e.g. "Ultra-thin wall injection"

    runs = relationship("ProductionRun", back_populates="machine")


class DefectCategory(Base):
    __tablename__ = "defect_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)            # e.g. "Short Mold", "Flash", "Warpage"
    severity_weight = Column(Float, default=1.0)               # higher = more critical defect

    details = relationship("DefectDetail", back_populates="category")


class ProductionRun(Base):
    __tablename__ = "production_runs"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id"))
    shift = Column(String)                                     # "Morning" / "Afternoon" / "Night"
    operator_name = Column(String)
    product_name = Column(String)
    material_batch = Column(String)
    run_date = Column(Date)
    units_produced = Column(Integer)
    units_rejected = Column(Integer)
    reject_rate = Column(Float)                                  # computed on insert
    risk_score = Column(Float)                                    # computed on insert
    risk_level = Column(String)                                    # LOW / MEDIUM / HIGH
    ml_risk_score = Column(Float, nullable=True)                   # trained-model prediction
    ml_risk_level = Column(String, nullable=True)                  # trained-model prediction
    auto_generated = Column(Boolean, default=False)                # True if created by the live feed simulator
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    machine = relationship("Machine", back_populates="runs")
    defects = relationship("DefectDetail", back_populates="run")


class DefectDetail(Base):
    __tablename__ = "defect_details"

    id = Column(Integer, primary_key=True, index=True)
    production_run_id = Column(Integer, ForeignKey("production_runs.id"))
    defect_category_id = Column(Integer, ForeignKey("defect_categories.id"))
    count = Column(Integer)

    run = relationship("ProductionRun", back_populates="defects")
    category = relationship("DefectCategory", back_populates="details")
