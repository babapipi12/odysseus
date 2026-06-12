"""OCR — extract text from image files using pytesseract (optional) or easyocr."""
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def ocr_image(image_path: str) -> str:
    """Extract text from an image file. Returns empty string if OCR unavailable."""
    path = Path(image_path)
    if not path.exists():
        return f"[OCR error: file not found: {image_path}]"

    # Try pytesseract first
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(path)
        text = pytesseract.image_to_string(img)
        logger.info("OCR (tesseract) extracted %d chars from %s", len(text), path.name)
        return text.strip()
    except ImportError:
        pass
    except Exception as exc:
        logger.warning("tesseract OCR failed: %s", exc)

    # Fall back to easyocr
    try:
        import easyocr
        reader = easyocr.Reader(["en"], verbose=False)
        results = reader.readtext(str(path), detail=0)
        text = "\n".join(results)
        logger.info("OCR (easyocr) extracted %d chars from %s", len(text), path.name)
        return text.strip()
    except ImportError:
        pass
    except Exception as exc:
        logger.warning("easyocr OCR failed: %s", exc)

    return "[OCR unavailable: install pytesseract or easyocr]"
