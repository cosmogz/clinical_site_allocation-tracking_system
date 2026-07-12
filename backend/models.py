from sqlalchemy import Column, String, Integer, Enum, Boolean, Text, ForeignKey, DateTime
from sqlalchemy.sql import func
from db import Base
import enum

class StudentProgram(enum.Enum):
    Diploma = "Diploma"
    Degree = "Degree"

class ProgressionStatus(enum.Enum):
    Active = "Active"
    Deferred = "Deferred"
    Dropped = "Dropped"

class SiteLevel(enum.Enum):
    Junior = "Junior"
    Senior = "Senior"

class SiteStatus(enum.Enum):
    Active = "Active"
    Suspended = "Suspended"
    Inactive = "Inactive"

class AllocationStatus(enum.Enum):
    Allocated = "Allocated"
    Completed = "Completed"
    Missed = "Missed"
    Orphaned_Pending_Reroute = "Orphaned_Pending_Reroute"

class ApprovalStatus(enum.Enum):
    Approved = "Approved"
    Rejected = "Rejected"
    Pending = "Pending"

class Student(Base):
    __tablename__ = "students"

    student_id = Column(String(50), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    program = Column(Enum(StudentProgram), nullable=False)
    current_year = Column(Integer, nullable=False)
    current_trimester = Column(Integer, nullable=False)
    status = Column(Enum(ProgressionStatus), default=ProgressionStatus.Active)
    last_excel_sync = Column(DateTime, default=func.now())

class ClinicalSite(Base):
    __tablename__ = "clinical_sites"

    site_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    capacity = Column(Integer, nullable=False)
    priority = Column(Integer, nullable=False)
    level = Column(Enum(SiteLevel), nullable=False)
    status = Column(Enum(SiteStatus), default=SiteStatus.Active)

class SiteEligibility(Base):
    __tablename__ = "site_eligibility"

    rule_id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey("clinical_sites.site_id", ondelete="CASCADE"))
    program = Column(Enum(StudentProgram), nullable=False)
    year = Column(Integer, nullable=False)
    trimester = Column(Integer, nullable=False)

class ClinicalLedger(Base):
    __tablename__ = "clinical_ledger"

    ledger_id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String(50), ForeignKey("students.student_id"))
    site_id = Column(Integer, ForeignKey("clinical_sites.site_id"))
    year = Column(Integer, nullable=False)
    trimester = Column(Integer, nullable=False)
    status = Column(Enum(AllocationStatus), default=AllocationStatus.Allocated)
    is_projection = Column(Boolean, default=False)
    requires_approval = Column(Boolean, default=False)
    approval_state = Column(Enum(ApprovalStatus), default=ApprovalStatus.Approved)
    co_ordinator_reason = Column(Text, nullable=True)
    co_ordinator_action = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
