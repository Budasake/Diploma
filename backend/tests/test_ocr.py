# ruff: noqa: F811  (pytest fixtures imported from test_materials are used as arguments)
"""OCR for scanned PDF pages (app/ingest/ocr.py + parse.py + pipeline.py).

Most tests replace Tesseract with a fake, like the fake embeddings, so they run
anywhere. `test_real_tesseract_reads_mongolian` runs only where Tesseract with
the "mon" language data is installed.
"""

import io
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.ingest import ocr, parse
from tests.sample_files import make_pdf
from tests.test_materials import course, materials, upload  # noqa: F401, F811  (fixtures)

OCR_TEXT = "Өгөгдлийн бүтэц: стек нь сүүлд орсныг эхэлж гаргадаг (LIFO) бүтэц юм."
TEXT_PAGE = "Loops repeat a block of code until the condition is false"


@pytest.fixture
def fake_ocr(monkeypatch):
    """Tesseract 'installed'; every page image reads as OCR_TEXT. Returns the call log."""
    calls = []

    def read(image):
        calls.append(image.size)
        return OCR_TEXT

    monkeypatch.setattr(ocr, "available", lambda: True)
    monkeypatch.setattr(ocr, "ocr_image", read)
    return calls


@pytest.fixture
def no_ocr(monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: False)


def test_scanned_page_is_read_with_ocr(fake_ocr, teacher, course):
    upload(teacher, course["id"], "scan.pdf", make_pdf(["", TEXT_PAGE]))

    [material] = materials(teacher, course["id"])
    assert material["status"] == "ready"
    assert material["ocr_pages"] == [1]
    chunks = teacher.get(f"/api/courses/{course['id']}/materials/{material['id']}/chunks")
    by_page = {c["page"]: c["text"] for c in chunks.json()}
    assert by_page[1] == OCR_TEXT  # citations still point at the right page
    assert by_page[2] == TEXT_PAGE


def test_pages_with_text_are_not_ocrd(fake_ocr, tmp_path):
    path = tmp_path / "a.pdf"
    path.write_bytes(make_pdf([TEXT_PAGE, TEXT_PAGE]))

    pages = parse.parse_file(path, "pdf")

    assert fake_ocr == []
    assert [p.ocr for p in pages] == [False, False]


def test_page_is_drawn_at_ocr_resolution(fake_ocr, tmp_path):
    path = tmp_path / "a.pdf"
    path.write_bytes(make_pdf([""]))  # 612 × 792 points = US letter

    parse.parse_file(path, "pdf")

    [(width, height)] = fake_ocr
    assert abs(width - 612 * 300 / 72) <= 1 and abs(height - 792 * 300 / 72) <= 1  # 2550 × 3300


def test_ocr_noise_is_not_kept(monkeypatch, tmp_path):
    monkeypatch.setattr(ocr, "available", lambda: True)
    monkeypatch.setattr(ocr, "ocr_image", lambda image: " | 3 ~ ")
    path = tmp_path / "a.pdf"
    path.write_bytes(make_pdf([""]))

    [page] = parse.parse_file(path, "pdf")

    assert (page.text, page.ocr) == ("", False)


def test_ocr_stops_at_the_page_limit(fake_ocr, monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "ocr_max_pages", 2)
    path = tmp_path / "a.pdf"
    path.write_bytes(make_pdf(["", "", ""]))

    pages = parse.parse_file(path, "pdf")

    assert [p.ocr for p in pages] == [True, True, False]


def test_without_tesseract_scan_is_no_text_with_reason(no_ocr, teacher, course):
    upload(teacher, course["id"], "scan.pdf", make_pdf(["", ""]))

    [material] = materials(teacher, course["id"])
    assert material["status"] == "no_text"
    assert material["error"] == "ocr_unavailable"
    assert material["ocr_pages"] is None


def test_ocr_text_is_not_treated_as_legacy_font(monkeypatch, tmp_path):
    """The old-font fix must not touch OCR text, even when other pages need it."""
    garbled = "Çîðèëãî " * 10  # "Зорилго" typed with an old Mongolian font
    ocr_page = parse.Page(2, "Café crème brûlée déjà vu", ocr=True)
    monkeypatch.setattr(parse, "parse_pdf", lambda path: [parse.Page(1, garbled), ocr_page])

    first, second = parse.parse_file(tmp_path / "a.pdf", "pdf")

    assert first.text.startswith("Зорилго")
    assert second.text.startswith("Café crème")


def test_available_is_false_when_switched_off(monkeypatch):
    monkeypatch.setattr(get_settings(), "ocr_enabled", False)
    ocr.available.cache_clear()
    try:
        assert ocr.available() is False
    finally:
        ocr.available.cache_clear()


def test_available_is_false_without_the_program(monkeypatch):
    monkeypatch.setattr(get_settings(), "ocr_enabled", True)
    monkeypatch.setattr(get_settings(), "tesseract_cmd", None)
    monkeypatch.setattr(ocr.shutil, "which", lambda name: None)
    monkeypatch.setattr(ocr, "_homebrew_tesseract", lambda: None)
    ocr.available.cache_clear()
    try:
        assert ocr.available() is False
    finally:
        ocr.available.cache_clear()


# ---------- real Tesseract (skipped when it is not installed) ----------

FONT = Path("/System/Library/Fonts/Supplemental/Arial.ttf")


def _real_ocr_ready(monkeypatch) -> bool:
    monkeypatch.setattr(get_settings(), "ocr_enabled", True)
    ocr.available.cache_clear()
    return ocr.available() and FONT.exists()


def test_real_tesseract_reads_mongolian(monkeypatch, tmp_path):
    try:
        if not _real_ocr_ready(monkeypatch):
            pytest.skip("Tesseract with 'mon' (or the test font) is not installed")
        from PIL import Image, ImageDraw, ImageFont

        image = Image.new("L", (2480, 600), 255)  # A4 width at 300 dpi
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(str(FONT), 56)
        draw.text((150, 150), "Өгөгдлийн бүтэц ба алгоритм", font=font, fill=0)
        draw.text((150, 300), "Стек нь сүүлд орсныг эхэлж гаргана", font=font, fill=0)
        buffer = io.BytesIO()
        image.save(buffer, format="PDF", resolution=300)  # a PDF with only a picture in it
        path = tmp_path / "scan.pdf"
        path.write_bytes(buffer.getvalue())

        [page] = parse.parse_file(path, "pdf")

        assert page.ocr
        for word in ("Өгөгдлийн", "бүтэц", "алгоритм", "Стек", "сүүлд"):
            assert word in page.text
    finally:
        ocr.available.cache_clear()
