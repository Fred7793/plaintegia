from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.db.database import ComplaintDB
from app.models.complaint import ComplaintCreate, PriorityOverride, PriorityEnum
from datetime import datetime
from typing import Optional


def create_complaint(db: Session, complaint: ComplaintCreate) -> ComplaintDB:
    db_complaint = ComplaintDB(
        text=complaint.text,
        submitter_name=complaint.submitter_name,
        submitter_email=complaint.submitter_email,
        channel=complaint.channel.value,
        location=complaint.location,
        incident_date=complaint.incident_date,
    )
    db.add(db_complaint)
    db.commit()
    db.refresh(db_complaint)
    return db_complaint


def get_complaint(db: Session, complaint_id: int) -> Optional[ComplaintDB]:
    return db.query(ComplaintDB).filter(ComplaintDB.id == complaint_id).first()


def list_complaints(
    db: Session,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> list[ComplaintDB]:
    q = db.query(ComplaintDB)
    if priority:
        q = q.filter(ComplaintDB.priority == priority)
    if status:
        q = q.filter(ComplaintDB.status == status)
    return q.order_by(desc(ComplaintDB.final_score)).offset(skip).limit(limit).all()


def update_complaint_score(
    db: Session,
    complaint_id: int,
    final_score: float,
    priority: str,
    llm_features: dict,
    ml_score: float,
    category: str,
    summary: str,
    shap_explanation: Optional[dict] = None,
) -> ComplaintDB:
    complaint = get_complaint(db, complaint_id)
    complaint.final_score = final_score
    complaint.priority = priority
    complaint.llm_features = llm_features
    complaint.ml_score = ml_score
    complaint.category = category
    complaint.summary = summary
    complaint.shap_explanation = shap_explanation
    db.commit()
    db.refresh(complaint)
    return complaint


def override_priority(db: Session, complaint_id: int, override: PriorityOverride) -> ComplaintDB:
    complaint = get_complaint(db, complaint_id)
    complaint.priority = override.priority.value
    complaint.officer_override = True
    complaint.officer_note = override.note
    db.commit()
    db.refresh(complaint)
    return complaint


def update_status(db: Session, complaint_id: int, status: str) -> ComplaintDB:
    complaint = get_complaint(db, complaint_id)
    complaint.status = status
    db.commit()
    db.refresh(complaint)
    return complaint


def get_stats(db: Session) -> dict:
    total = db.query(ComplaintDB).count()
    by_priority = {}
    for p in ["P1_CRITIQUE", "P2_URGENT", "P3_NORMAL", "P4_FAIBLE"]:
        by_priority[p] = db.query(ComplaintDB).filter(ComplaintDB.priority == p).count()
    by_status = {}
    for s in ["en_attente", "en_cours", "resolu", "clos"]:
        by_status[s] = db.query(ComplaintDB).filter(ComplaintDB.status == s).count()
    return {"total": total, "by_priority": by_priority, "by_status": by_status}
