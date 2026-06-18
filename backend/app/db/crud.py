from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.db.database import ComplaintDB, AuditLogDB, TrainingFeedbackDB, UserDB, AttachmentDB
from app.models.complaint import ComplaintCreate, PriorityOverride
from typing import Optional


# ── Complaints ────────────────────────────────────────────────────────────────

def create_complaint(db: Session, complaint: ComplaintCreate, user_id: int = None) -> ComplaintDB:
    db_complaint = ComplaintDB(
        text=complaint.text,
        submitter_name=complaint.submitter_name,
        submitter_email=complaint.submitter_email,
        channel=complaint.channel.value,
        location=complaint.location,
        incident_date=complaint.incident_date,
        created_by_id=user_id,
    )
    db.add(db_complaint)
    db.commit()
    db.refresh(db_complaint)
    return db_complaint


def set_anonymized_text(db: Session, complaint_id: int, text_anon: str):
    c = get_complaint(db, complaint_id)
    if c:
        c.text_anonymized = text_anon
        db.commit()


def get_complaint(db: Session, complaint_id: int) -> Optional[ComplaintDB]:
    return db.query(ComplaintDB).filter(ComplaintDB.id == complaint_id).first()


def list_complaints(
    db: Session,
    priority: str = None,
    status: str = None,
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
    c = get_complaint(db, complaint_id)
    if c is None:
        return None
    c.final_score = final_score
    c.priority = priority
    c.llm_features = llm_features
    c.ml_score = ml_score
    c.category = category
    c.summary = summary
    c.shap_explanation = shap_explanation
    db.commit()
    db.refresh(c)
    return c


def override_priority(
    db: Session,
    complaint_id: int,
    override: PriorityOverride,
    officer_id: int = None,
) -> ComplaintDB:
    c = get_complaint(db, complaint_id)
    c.priority = override.priority.value
    c.officer_override = True
    c.officer_note = override.note
    c.officer_id = officer_id
    db.commit()
    db.refresh(c)
    return c


def update_status(db: Session, complaint_id: int, status: str) -> ComplaintDB:
    c = get_complaint(db, complaint_id)
    c.status = status
    db.commit()
    db.refresh(c)
    return c


def get_stats(db: Session) -> dict:
    total = db.query(ComplaintDB).count()
    by_priority = {p: db.query(ComplaintDB).filter(ComplaintDB.priority == p).count()
                   for p in ["P1_CRITIQUE", "P2_URGENT", "P3_NORMAL", "P4_FAIBLE"]}
    by_status = {s: db.query(ComplaintDB).filter(ComplaintDB.status == s).count()
                 for s in ["en_attente", "en_cours", "resolu", "clos"]}
    return {"total": total, "by_priority": by_priority, "by_status": by_status}


# ── Audit log ─────────────────────────────────────────────────────────────────

def add_audit(
    db: Session,
    action: str,
    complaint_id: int = None,
    user: UserDB = None,
    details: dict = None,
):
    entry = AuditLogDB(
        action=action,
        complaint_id=complaint_id,
        user_id=getattr(user, "id", None),
        username=getattr(user, "username", "anonymous"),
        details=details or {},
    )
    db.add(entry)
    db.commit()


def list_audit(db: Session, complaint_id: int = None, limit: int = 100) -> list[AuditLogDB]:
    q = db.query(AuditLogDB).order_by(desc(AuditLogDB.timestamp))
    if complaint_id:
        q = q.filter(AuditLogDB.complaint_id == complaint_id)
    return q.limit(limit).all()


# ── Training feedback ─────────────────────────────────────────────────────────

def save_feedback(
    db: Session,
    complaint: ComplaintDB,
    old_priority: str,
    officer_id: int = None,
):
    fb = TrainingFeedbackDB(
        complaint_id=complaint.id,
        original_priority=old_priority,
        corrected_priority=complaint.priority,
        original_score=complaint.final_score,
        llm_features=complaint.llm_features,
        officer_id=officer_id,
    )
    db.add(fb)
    db.commit()


def list_feedback(db: Session, limit: int = 1000) -> list[TrainingFeedbackDB]:
    return db.query(TrainingFeedbackDB).order_by(desc(TrainingFeedbackDB.created_at)).limit(limit).all()


# ── Attachments ───────────────────────────────────────────────────────────────

def add_attachment(
    db: Session,
    complaint_id: int,
    filename: str,
    file_type: str,
    file_size: int,
    storage_path: str,
    ocr_text: str = "",
    user_id: int = None,
) -> AttachmentDB:
    att = AttachmentDB(
        complaint_id=complaint_id,
        filename=filename,
        file_type=file_type,
        file_size=file_size,
        storage_path=storage_path,
        ocr_text=ocr_text,
        uploaded_by_id=user_id,
    )
    db.add(att)
    db.commit()
    db.refresh(att)
    return att


def list_attachments(db: Session, complaint_id: int) -> list[AttachmentDB]:
    return db.query(AttachmentDB).filter(AttachmentDB.complaint_id == complaint_id).all()


def get_ocr_supplement(db: Session, complaint_id: int) -> str:
    """Concatenate all OCR texts for a complaint."""
    atts = list_attachments(db, complaint_id)
    parts = [a.ocr_text for a in atts if a.ocr_text and a.ocr_text.strip()]
    return "\n\n".join(parts)
