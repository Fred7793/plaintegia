from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db import crud
from app.core.deps import require_officier
from app.services.clustering import cluster_complaints, MIN_COMPLAINTS

router = APIRouter(prefix="/api/clusters", tags=["clusters"])


@router.get("/")
def get_clusters(
    db: Session = Depends(get_db),
    _: object = Depends(require_officier),
):
    """Run K-Means clustering on all scored complaints and return cluster groups."""
    complaints = crud.list_complaints(db, limit=1000)
    scored = [c for c in complaints if c.final_score is not None]
    if len(scored) < MIN_COMPLAINTS:
        raise HTTPException(
            status_code=422,
            detail=f"Minimum {MIN_COMPLAINTS} plaintes scorées requises (actuellement {len(scored)}).",
        )
    return cluster_complaints(scored)
