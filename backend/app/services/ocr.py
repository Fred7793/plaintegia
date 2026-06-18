"""OCR service — extracts text from images and PDFs.

Supports:
  - Images (JPEG, PNG, WEBP): pytesseract + Pillow
  - PDFs: PyMuPDF (text layer first, Tesseract fallback per page)

Both backends are optional — if not installed or Tesseract binary is missing,
an empty string is returned and the scoring pipeline continues normally.
"""
import logging

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/tiff",
    "application/pdf",
}

MAX_FILE_SIZE_MB = 20


def extract_text(file_path: str, mime_type: str) -> str:
    """Return OCR text or empty string on any failure."""
    try:
        if mime_type.startswith("image/"):
            return _ocr_image(file_path)
        elif mime_type == "application/pdf":
            return _ocr_pdf(file_path)
    except Exception as exc:
        logger.warning("ocr_failed", path=file_path, mime=mime_type, error=str(exc))
    return ""


def _ocr_image(path: str) -> str:
    import pytesseract
    from PIL import Image

    img = Image.open(path)
    # Try French first, fall back to French+English
    text = pytesseract.image_to_string(img, lang="fra")
    if not text.strip():
        text = pytesseract.image_to_string(img, lang="fra+eng")
    return text.strip()


def _ocr_pdf(path: str) -> str:
    import fitz  # PyMuPDF

    doc = fitz.open(path)
    pages_text = []
    for page in doc:
        text = page.get_text("text").strip()
        if text:
            pages_text.append(text)
        else:
            # No text layer — render page as image and OCR it
            pix = page.get_pixmap(dpi=200)
            img_bytes = pix.tobytes("png")
            try:
                import pytesseract
                from PIL import Image
                import io
                img = Image.open(io.BytesIO(img_bytes))
                pages_text.append(pytesseract.image_to_string(img, lang="fra").strip())
            except Exception:
                pass
    doc.close()
    return "\n\n".join(p for p in pages_text if p)
