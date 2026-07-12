from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/sites/live-status")
def get_live_site_status(term_year: int, term_trimester: int):
    return [
        {"site_id": 1, "name": "General Hospital A", "capacity": 10, "current_count": 5},
        {"site_id": 2, "name": "General Hospital B", "capacity": 15, "current_count": 15}, # Full
        {"site_id": 3, "name": "Community Clinic C", "capacity": 5, "current_count": 2}
    ]

class OverrideRequest(BaseModel):
    reason: str
    target_site_id: int

@app.post("/api/students/{student_id}/missed")
def handle_missed_site(student_id: str, override: OverrideRequest):
    return {"status": "Success", "message": "Override applied successfully."}
