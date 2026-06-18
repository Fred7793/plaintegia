from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db import crud
from app.models.complaint import ComplaintCreate, ComplaintResponse, PriorityOverride, ScoreDetail
from app.services.hybrid_scorer import score_complaint

router = APIRouter(prefix="/api/complaints", tags=["complaints"])


def _format(c) -> dict:
    return {
        "id": c.id,
        "text": c.text,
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


@router.post("/", response_model=dict, status_code=201)
def submit_complaint(
    payload: ComplaintCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    complaint = crud.create_complaint(db, payload)
    background_tasks.add_task(_do_scoring, complaint.id, payload.text, db)
    return {"id": complaint.id, "message": "Plainte reçue, analyse en cours."}


@router.get("/", response_model=list[dict])
def list_complaints(
    priority: str = None,
    status: str = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    complaints = crud.list_complaints(db, priority=priority, status=status, skip=skip, limit=limit)
    return [_format(c) for c in complaints]


@router.get("/{complaint_id}", response_model=dict)
def get_complaint(complaint_id: int, db: Session = Depends(get_db)):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    return _format(c)


@router.put("/{complaint_id}/priority")
def override_priority(
    complaint_id: int,
    payload: PriorityOverride,
    db: Session = Depends(get_db),
):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    c = crud.override_priority(db, complaint_id, payload)
    return {"id": c.id, "priority": c.priority, "officer_override": True}


@router.put("/{complaint_id}/status")
def update_status(complaint_id: int, status: str, db: Session = Depends(get_db)):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    c = crud.update_status(db, complaint_id, status)
    return {"id": c.id, "status": c.status}


@router.post("/{complaint_id}/rescore")
def rescore(complaint_id: int, db: Session = Depends(get_db)):
    c = crud.get_complaint(db, complaint_id)
    if not c:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    _do_scoring(complaint_id, c.text, db)
    return {"id": complaint_id, "message": "Re-scoring effectué"}
