"""
OCR for scanned PDF pages: a page that is only a picture has no text for pypdf to
read, so we draw the page as an image and let Tesseract read the letters.

Tesseract is a separate program (not a Python package):
    macOS:  brew install tesseract tesseract-lang
    Ubuntu: apt install tesseract-ocr tesseract-ocr-mon
If it is missing, `available()` is False and image-only pages stay empty, exactly
as before OCR existed — nothing breaks.
"""

import logging
import shutil
from functools import cache
from pathlib import Path

from app.core.config import get_settings

log = logging.getLogger(__name__)

# A page with fewer letters than this is treated as "picture only" (page numbers,
# a header or a scanner stamp can still give a few characters).
MIN_TEXT_CHARS = 25


@cache
def available() -> bool:
    """True when OCR is switched on and Tesseract with every wanted language is installed."""
    settings = get_settings()
    if not settings.ocr_enabled:
        return False
    try:
        import pytesseract
    except ImportError:
        return False
    cmd = settings.tesseract_cmd or shutil.which("tesseract") or _homebrew_tesseract()
    if not cmd:
        log.warning("OCR off: the `tesseract` program was not found")
        return False
    pytesseract.pytesseract.tesseract_cmd = cmd
    try:
        installed = set(pytesseract.get_languages(config=""))
    except Exception:  # broken install
        log.exception("OCR off: tesseract could not run")
        return False
    missing = set(settings.ocr_languages.split("+")) - installed
    if missing:
        log.warning("OCR off: tesseract language data missing: %s", ", ".join(sorted(missing)))
        return False
    return True


def _homebrew_tesseract() -> str | None:
    """Servers started from an app (not a terminal) often lack Homebrew in PATH."""
    for folder in ("/opt/homebrew/bin", "/usr/local/bin"):
        path = Path(folder) / "tesseract"
        if path.is_file():
            return str(path)
    return None


def needs_ocr(text: str) -> bool:
    return sum(ch.isalnum() for ch in text) < MIN_TEXT_CHARS


def ocr_pdf_pages(path: Path, page_numbers: list[int]) -> dict[int, str]:
    """Read the given 1-based pages of a PDF with Tesseract → {page number: raw text}."""
    import pypdfium2

    settings = get_settings()
    scale = settings.ocr_dpi / 72  # PDF units are 1/72 inch
    out: dict[int, str] = {}
    pdf = pypdfium2.PdfDocument(path)
    try:
        for number in page_numbers[: settings.ocr_max_pages]:
            page = pdf[number - 1]
            image = page.render(scale=scale, grayscale=True).to_pil()
            out[number] = ocr_image(image)
            page.close()
    finally:
        pdf.close()
    return out


def ocr_image(image) -> str:
    """Tesseract on one PIL image. psm 3 = find the text blocks on the page by itself."""
    import pytesseract

    return pytesseract.image_to_string(image, lang=get_settings().ocr_languages, config="--psm 3")
