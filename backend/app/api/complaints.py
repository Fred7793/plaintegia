from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.db.database import get_db, SessionLocal, UserDB
from app.db import crud
from app.models.complaint import ComplaintCreate, PriorityOverride
from app.services.hybrid_scorer import score_complaint
from app.services.anonymizer import anonymize
from app.services.similarity import find_similar
from app.core.deps import get_optional_user, require_officier
from app.config import settings
from app.core.logging import get_logger

router = APIRouter(prefix="/api/complaints", tags=["complaints"])
logger = get_logger(__name__)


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


def _do_scoring_sync(complaint_id: int, text: str) -> None:
    """Runs in a BackgroundTask thread — creates its own DB session."""
    db = SessionLocal()
    try:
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
        logger.info("scoring_done", complaint_id=complaint_id,
                    priority=detail.priority.value, score=detail.final_score)
        if detail.priority.value in ("P1_CRITIQUE", "P2_URGENT"):
            from app.services.ws_manager import manager
            from app.core.event_loop import run_coroutine_from_thread
            run_coroutine_from_thread(manager.broadcast({
                "type": "new_complaint",
                "id": complaint_id,
                "priority": detail.priority.value,
                "score": detail.final_score,
            }))
    except Exception as exc:
        logger.exception("scoring_failed", complaint_id=complaint_id, error=str(exc))
    finally:
        db.close()


async def _enqueue_or_background(complaint_id: int, text: str, background_tasks: BackgroundTasks) -> str:
    """Use ARQ if Redis is configured, otherwise fall back to BackgroundTasks."""
    if settings.redis_url:
        pool = None
        try:
            from arq import create_pool
            from arq.connections import RedisSettings
            pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
            await pool.enqueue_job("score_complaint_task", complaint_id, text)
            logger.info("job_enqueued", complaint_id=complaint_id)
            return "queued"
        except Exception as exc:
            logger.warning("arq_fallback", error=str(exc))
        finally:
            if pool is not None:
                await pool.aclose()
    background_tasks.add_task(_do_scoring_sync, complaint_id, text)
    return "background"


@router.post("/", response_model=dict, status_code=201)
async def submit_complaint(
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
    mode = await _enqueue_or_background(complaint.id, payload.text, background_tasks)
    logger.info("complaint_submitted", complaint_id=complaint.id, mode=mode)
    return {"id": complaint.id, "message": "Plainte reçue, analyse en cours.", "mode": mode}


@router.get("/", response_model=list[dict])
def list_complaints(
    priority: str = None,
    status: str = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_officier),
):
    complaints = crud.list_complaints(db, priority=priority, status=status, skip=skip, limit=limit)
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
    _do_scoring_sync(complaint_id, c.text)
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
