from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db import engine, Base

# Create tables if not exists (though we rely on init_db.py for enums/complex schema)
# Base.metadata.create_all(bind=engine)

app = FastAPI(title="Clinical Allocation & Tracking System (CATS)")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "CATS API is running"}

from fastapi import UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from db import get_db
from ingestion import ingest_students_excel

@app.post("/api/students/upload")
async def upload_students(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(('.xls', '.xlsx')):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an Excel file.")

    try:
        contents = await file.read()
        result = ingest_students_excel(contents, db)
        return {"status": "Success", "message": f"Ingested {result['added']} new, updated {result['updated']} students."}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

from pydantic import BaseModel
from typing import Optional
from models import ClinicalLedger, Student, ClinicalSite, SiteEligibility, AllocationStatus, StudentProgram, SiteStatus, ProgressionStatus

class AllocationRequest(BaseModel):
    year: int
    trimester: int

@app.post("/api/allocations/run")
def trigger_allocation_engine(req: AllocationRequest, db: Session = Depends(get_db)):
    # 1. Fetch Students
    db_students = db.query(Student).filter(
        Student.current_year == req.year,
        Student.current_trimester == req.trimester,
        Student.status == ProgressionStatus.Active
    ).all()

    if not db_students:
        raise HTTPException(status_code=400, detail="No active students found for this term.")

    students_list = [
        {"id": s.student_id, "program": s.program.value, "current_year": s.current_year, "current_trimester": s.current_trimester}
        for s in db_students
    ]

    # 2. Fetch Sites
    db_sites = db.query(ClinicalSite).filter(ClinicalSite.status == SiteStatus.Active).all()
    sites_list = [
        {"id": st.site_id, "name": st.name, "capacity": st.capacity, "priority": st.priority, "level": st.level.value}
        for st in db_sites
    ]

    # 3. Fetch Eligibility Matrix
    db_eligibility = db.query(SiteEligibility).all()
    eligibility_list = [
        {"site_id": e.site_id, "program": e.program.value, "year": e.year, "trimester": e.trimester}
        for e in db_eligibility
    ]

    # 4. Fetch History (to prevent repeats)
    student_ids = [s["id"] for s in students_list]
    past_ledgers = db.query(ClinicalLedger).filter(
        ClinicalLedger.student_id.in_(student_ids),
        ClinicalLedger.status == AllocationStatus.Completed
    ).all()

    history_list = {(l.student_id, l.site_id) for l in past_ledgers}

    # 5. Run Engine
    from allocation_engine import run_allocation_engine
    result = run_allocation_engine(students_list, sites_list, history_list, eligibility_list)

    if not result["success"]:
        raise HTTPException(status_code=422, detail="Solver could not find a feasible allocation.")

    # 6. Save to Ledger
    allocations = result["allocations"]
    for alloc in allocations:
        new_ledger = ClinicalLedger(
            student_id=alloc["student_id"],
            site_id=alloc["site_id"],
            year=req.year,
            trimester=req.trimester,
            status=AllocationStatus.Allocated,
            is_projection=False
        )
        db.add(new_ledger)

    db.commit()
    return {"status": "Success", "message": f"Successfully allocated {len(allocations)} students."}

class OverrideRequest(BaseModel):
    reason: str
    target_site_id: int

@app.post("/api/students/{student_id}/missed")
def handle_missed_site(student_id: str, override: OverrideRequest, db: Session = Depends(get_db)):
    """
    Scenario A: Student Missed Site Workflow
    System updates status to Missed. Cannot receive subsequent allocations until an override form is compiled.
    """
    # Find the current active allocation
    ledger_entry = db.query(ClinicalLedger).filter(
        ClinicalLedger.student_id == student_id,
        ClinicalLedger.status == AllocationStatus.Allocated
    ).first()

    if not ledger_entry:
        raise HTTPException(status_code=404, detail="No active allocation found for this student.")

    # Check destination capacity
    target_site = db.query(ClinicalSite).filter(ClinicalSite.site_id == override.target_site_id).first()
    if not target_site:
        raise HTTPException(status_code=404, detail="Target site not found.")

    current_count = db.query(ClinicalLedger).filter(
        ClinicalLedger.site_id == override.target_site_id,
        ClinicalLedger.status == AllocationStatus.Allocated
    ).count()

    if current_count >= target_site.capacity:
        raise HTTPException(status_code=400, detail="Target site is fully locked out (capacity reached).")

    # Update state
    ledger_entry.status = AllocationStatus.Missed
    ledger_entry.co_ordinator_reason = override.reason
    ledger_entry.co_ordinator_action = f"Rerouted to Site {override.target_site_id}"

    # Create new allocation
    new_allocation = ClinicalLedger(
        student_id=student_id,
        site_id=override.target_site_id,
        year=ledger_entry.year,
        trimester=ledger_entry.trimester,
        status=AllocationStatus.Allocated,
        is_projection=False
    )

    db.add(new_allocation)
    db.commit()
    return {"status": "Success", "message": "Override applied successfully."}

class SuspendRequest(BaseModel):
    reallocate_strategy: str # 'DISTRIBUTE_SAME_LEVEL' or 'BULK_EMPTY_TRANSFER'
    target_site_id: Optional[int] = None

@app.post("/api/sites/{site_id}/suspend")
def suspend_clinical_site(site_id: int, req: SuspendRequest, db: Session = Depends(get_db)):
    """
    Scenario B: Site Suspension Workflow
    """
    site = db.query(ClinicalSite).filter(ClinicalSite.site_id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found.")

    # 1. Flag site as Suspended
    site.status = SiteStatus.Suspended

    # 2. Extract affected students
    affected_ledgers = db.query(ClinicalLedger).filter(
        ClinicalLedger.site_id == site_id,
        ClinicalLedger.status == AllocationStatus.Allocated
    ).all()

    if req.reallocate_strategy == 'BULK_EMPTY_TRANSFER':
        if not req.target_site_id:
            raise HTTPException(status_code=400, detail="Target site ID required for bulk transfer.")

        target_site = db.query(ClinicalSite).filter(ClinicalSite.site_id == req.target_site_id).first()
        current_count = db.query(ClinicalLedger).filter(
            ClinicalLedger.site_id == req.target_site_id,
            ClinicalLedger.status == AllocationStatus.Allocated
        ).count()

        if current_count + len(affected_ledgers) > target_site.capacity:
            raise HTTPException(status_code=400, detail="Target site cannot hold the bulk transfer safely.")

        for ledger in affected_ledgers:
            ledger.site_id = req.target_site_id

    elif req.reallocate_strategy == 'DISTRIBUTE_SAME_LEVEL':
        # Simple redistribution logic (assigning progressively to open sites)
        open_sites = db.query(ClinicalSite).filter(
            ClinicalSite.status == SiteStatus.Active,
            ClinicalSite.level == site.level,
            ClinicalSite.site_id != site_id
        ).all()

        unassigned = []
        for ledger in affected_ledgers:
            assigned = False
            for open_site in open_sites:
                current_count = db.query(ClinicalLedger).filter(
                    ClinicalLedger.site_id == open_site.site_id,
                    ClinicalLedger.status == AllocationStatus.Allocated
                ).count()
                if current_count < open_site.capacity:
                    ledger.site_id = open_site.site_id
                    db.flush()
                    assigned = True
                    break
            if not assigned:
                unassigned.append(ledger.student_id)
                ledger.status = AllocationStatus.Orphaned_Pending_Reroute

        if unassigned:
            db.commit()
            return {
                "status": "Partial Success",
                "message": f"Suspended site, but {len(unassigned)} students became orphaned due to capacity limits.",
                "orphaned_students": unassigned
            }

    else:
        raise HTTPException(status_code=400, detail="Unknown reallocation strategy.")

    db.commit()
    return {"status": "Success", "message": f"Successfully re-routed {len(affected_ledgers)} students."}

@app.get("/api/sites/live-status")
def get_live_site_status(term_year: int, term_trimester: int, db: Session = Depends(get_db)):
    """Used by the frontend OverrideModal to show live capacities"""
    sites = db.query(ClinicalSite).filter(ClinicalSite.status == SiteStatus.Active).all()

    result = []
    for site in sites:
        current_count = db.query(ClinicalLedger).filter(
            ClinicalLedger.site_id == site.site_id,
            ClinicalLedger.year == term_year,
            ClinicalLedger.trimester == term_trimester,
            ClinicalLedger.status == AllocationStatus.Allocated
        ).count()

        result.append({
            "site_id": site.site_id,
            "name": site.name,
            "capacity": site.capacity,
            "current_count": current_count
        })

    return result
