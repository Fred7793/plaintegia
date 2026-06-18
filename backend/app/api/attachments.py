import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from app.db.database import get_db, UserDB, AttachmentDB
from app.db import crud
from app.core.deps import require_officier, get_optional_user
from app.services.ocr import extract_text, ALLOWED_MIME_TYPES, MAX_FILE_SIZE_MB
from app.core.logging import get_logger

router = APIRouter(prefix="/api/complaints", tags=["attachments"])
logger = get_logger(__name__)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", os.path.join(PROJECT_ROOT, "data", "attachments"))
_MAX_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


def _format_attachment(a) -> dict:
    return {
        "id": a.id,
        "filename": a.filename,
        "file_type": a.file_type,
        "file_size": a.file_size,
        "ocr_text": a.ocr_text,
        "uploaded_at": a.uploaded_at,
        "has_ocr": bool(a.ocr_text and a.ocr_text.strip()),
    }


def _safe_extension(filename: str, mime_type: str) -> str:
    """Return a safe file extension derived from the MIME type, not the raw filename."""
    mime_to_ext = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/tiff": ".tiff",
        "application/pdf": ".pdf",
    }
    return mime_to_ext.get(mime_type, ".bin")


def _process_attachment(attachment_id: int, file_path: str, mime_type: str, complaint_id: int) -> None:
    """Background task: OCR then rescore with enriched text."""
    from app.db.database import SessionLocal
    db = SessionLocal()
    try:
        ocr_text = extract_text(file_path, mime_type) or ""

        # Update attachment record (use direct import — AttachmentDB is already imported at top)
        att = db.query(AttachmentDB).filter_by(id=attachment_id).first()
        if att:
            att.ocr_text = ocr_text
            db.commit()
            logger.info("ocr_complete", attachment_id=attachment_id, chars=len(ocr_text))

        if ocr_text.strip():
            complaint = crud.get_complaint(db, complaint_id)
            if complaint:
                combined = (complaint.text or "") + "\n\n[PIÈCE JOINTE OCR]\n" + ocr_text
                from app.services.hybrid_scorer import score_complaint
                detail = score_complaint(combined)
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
                logger.info("rescore_after_ocr", complaint_id=complaint_id, new_score=detail.final_score)
    except Exception as exc:
        logger.exception("attachment_processing_failed", attachment_id=attachment_id, error=str(exc))
    finally:
        db.close()


@router.post("/{complaint_id}/attachments", status_code=201)
async def upload_attachment(
    complaint_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: UserDB | None = Depends(get_optional_user),
):
    complaint = crud.get_complaint(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Plainte introuvable")

    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Type de fichier non supporté. Acceptés : {', '.join(ALLOWED_MIME_TYPES)}",
        )

    # Stream-read with a hard cap to avoid loading multi-GB files into RAM
    content = await file.read(_MAX_BYTES + 1)
    if len(content) > _MAX_BYTES:
        raise HTTPException(status_code=413, detail=f"Fichier trop volumineux (max {MAX_FILE_SIZE_MB} Mo)")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    # Extension derived from validated MIME type — never from client-supplied filename
    ext = _safe_extension(file.filename or "", file.content_type)
    stored_name = f"{complaint_id}_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, stored_name)

    with open(file_path, "wb") as f:
        f.write(content)

    att = crud.add_attachment(
        db=db,
        complaint_id=complaint_id,
        filename=file.filename or stored_name,
        file_type=file.content_type,
        file_size=len(content),
        storage_path=file_path,
        ocr_text="",
        user_id=getattr(current_user, "id", None),
    )
    logger.info("attachment_uploaded", complaint_id=complaint_id, filename=file.filename, size=len(content))

    background_tasks.add_task(_process_attachment, att.id, file_path, file.content_type, complaint_id)

    return {
        **_format_attachment(att),
        "message": "Fichier reçu — extraction OCR en cours.",
    }


@router.get("/{complaint_id}/attachments")
def list_attachments(
    complaint_id: int,
    db: Session = Depends(get_db),
    _: UserDB = Depends(require_officier),
):
    complaint = crud.get_complaint(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Plainte introuvable")
    return [_format_attachment(a) for a in crud.list_attachments(db, complaint_id)]
