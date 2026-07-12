from db import SessionLocal
from models import ClinicalSite, SiteStatus, SiteLevel

def seed():
    db = SessionLocal()
    sites = [
        ClinicalSite(name="General Hospital A", capacity=10, priority=1, level=SiteLevel.Senior, status=SiteStatus.Active),
        ClinicalSite(name="General Hospital B", capacity=15, priority=2, level=SiteLevel.Senior, status=SiteStatus.Active),
        ClinicalSite(name="Community Clinic C", capacity=5, priority=1, level=SiteLevel.Junior, status=SiteStatus.Active),
        ClinicalSite(name="Community Clinic D", capacity=2, priority=2, level=SiteLevel.Junior, status=SiteStatus.Active)
    ]
    for s in sites:
        db.add(s)
    db.commit()
    db.close()
    print("Seed data loaded.")

if __name__ == "__main__":
    seed()
