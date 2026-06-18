from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.crud import list_audit
from app.core.deps import require_officier

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/")
def get_audit_log(
    complaint_id: int = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    _: object = Depends(require_officier),
):
    entries = list_audit(db, complaint_id=complaint_id, limit=limit)
    return [
        {
            "id": e.id,
            "timestamp": e.timestamp,
            "username": e.username,
            "action": e.action,
            "complaint_id": e.complaint_id,
            "details": e.details,
        }
        for e in entries
    ]
