from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.db.database import get_db, UserDB
from app.db import crud
from app.models.complaint import ComplaintCreate, PriorityOverride
from app.services.hybrid_scorer import score_complaint
from app.services.anonymizer import anonymize
from app.services.similarity import find_similar
from app.core.deps import get_optional_user, require_officier

router = APIRouter(prefix="/api/complaints", tags=["complaints"])


def _format(c) -> dict:
    return {
        "id": c.id,
        "text": c.text_anonymized or c.text,
        "submitter_name": c.submitter_name,
        "channel": c.channel,
        "location": c.location,
        "incident_date": c.incident_date,
        "created_at": c.created_at,
        "status": c.status,
        "priority": c.priority,
        "final_score": c.final_score,
        "category": c.category,
        "summary": c.summary,
        "officer_override": c.officer_override,
        "officer_note": c.officer_note,
        "score_detail": {
            "llm_features": c.llm_features,
            "ml_score": c.ml_score,
            "final_score": c.final_score,
            "priority": c.priority,
            "shap_explanation": c.shap_explanation,
        } if c.llm_features else None,
    }


def _do_scoring(complaint_id: int, text: str, db: Session):
    detail = score_complaint(text)
    crud.update_complaint_score(
        db=db,
        complaint_id=complaint_id,
        final_score=detail.final_score,
        priority=detail.priority.value,
        llm_features=detail.llm_features.model_dump() if detail.llm_features else {},
        ml_score=detail.ml_score,
        category=detail.llm_features.category if detail.llm_features else "autre",
        summary=detail.llm_features.summary if detail.llm_features else "",
        shap_explanation=detail.shap_explanation,
    )
    from app.services.ws_manager import manager
    import asyncio
    priority = detail.priority.value
    if priority in ("P1_CRITIQUE", "P2_URGENT"):
        try:
            loop = asyncio.get_event_loop()
            loop.run_until_complete(manager.broadcast({
                "type": "new_complaint",
                "id": complaint_id,
                "priority": priority,
                "score": detail.final_score,
            }))
        except Exception:
            pass


@router.post("/", response_model=dict, status_code=201)
def submit_complaint(
    payload: ComplaintCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: UserDB | None = Depends(get_optional_user),
):
    text_anon = anonymize(payload.text)
    complaint = crud.create_complaint(db, payload, user_id=getattr(current_user, "id", None))
    crud.set_anonymized_text(db, complaint.id, text_anon)
    crud.add_audit(db, action="submit", complaint_id=complaint.id, user=current_user,
                   details={"channel": payload.channel})
    background_tasks.add_task(_do_scoring, complaint.id, payload.text, db)
    return {"id": complaint.id, "message": "Plainte reçue, analyse en cours."}


@router.get("/", response_model=list[dict])
def list_complaints(
    priority: str = None,
    status: str = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_officier),
):
    complaints = crud.list_complaints(db, priority=priority, status=status, skip=skip, limit=limit)
    for c in complaints:
        crud.add_audit(db, action="view", complaint_id=c.id, user=current_user)
    return [_format(c) for c in complaints]


@router.get("/{complaint_id}", response_model=dict)
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_officier),
):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    crud.add_audit(db, action="view", complaint_id=complaint_id, user=current_user)
    return _format(c)


@router.put("/{complaint_id}/priority")
def override_priority(
    complaint_id: int,
    payload: PriorityOverride,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_officier),
):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    old_priority = c.priority
    c = crud.override_priority(db, complaint_id, payload, officer_id=current_user.id)
    crud.save_feedback(db, c, old_priority=old_priority, officer_id=current_user.id)
    crud.add_audit(db, action="override", complaint_id=complaint_id, user=current_user,
                   details={"from": old_priority, "to": payload.priority.value, "note": payload.note})
    return {"id": c.id, "priority": c.priority, "officer_override": True}


@router.put("/{complaint_id}/status")
def update_status(
    complaint_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_officier),
):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    c = crud.update_status(db, complaint_id, status)
    crud.add_audit(db, action="status_change", complaint_id=complaint_id, user=current_user,
                   details={"status": status})
    return {"id": c.id, "status": c.status}


@router.post("/{complaint_id}/rescore")
def rescore(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_officier),
):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    _do_scoring(complaint_id, c.text, db)
    crud.add_audit(db, action="rescore", complaint_id=complaint_id, user=current_user)
    return {"id": complaint_id, "message": "Re-scoring effectué"}


@router.get("/{complaint_id}/similar")
def similar_complaints(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_officier),
):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    all_complaints = crud.list_complaints(db, limit=500)
    results = find_similar(c, all_complaints)
    return results
