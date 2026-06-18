"""ARQ async worker — handles complaint scoring jobs reliably.

Run with: python -m arq app.workers.worker.WorkerSettings
"""
import os
from arq.connections import RedisSettings
from app.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


async def score_complaint_task(ctx, complaint_id: int, text: str) -> dict:
    from app.db.database import SessionLocal
    from app.db import crud
    from app.services.hybrid_scorer import score_complaint

    log = logger.bind(complaint_id=complaint_id)
    log.info("scoring_start")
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
        # WebSocket broadcast intentionally omitted: the ARQ worker is a separate process
        # and cannot reach connections held in the FastAPI process memory.
        # The FastAPI BackgroundTask path handles real-time notifications instead.
        log.info("scoring_done", priority=detail.priority.value, score=detail.final_score)
        return {"complaint_id": complaint_id, "priority": detail.priority.value}
    except Exception as exc:
        log.exception("scoring_failed", error=str(exc))
        raise
    finally:
        db.close()


class WorkerSettings:
    functions = [score_complaint_task]
    redis_settings = RedisSettings.from_dsn(
        settings.redis_url or "redis://localhost:6379"
    )
    max_jobs = 10
    job_timeout = 120
    keep_result = 3600
