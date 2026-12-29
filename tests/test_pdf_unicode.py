"""Unicode and unsupported-symbol PDF text handling."""

from src.ingestion import (
    PDFValidationError,
    _contains_hangul,
    _has_garbled_symbol_text,
    extract_pdf_pages,
)
from pathlib import Path


def test_hangul_unicode_is_recognized():
    text = "안녕하세요 Korean revision"
    assert _contains_hangul(text)
    assert not _has_garbled_symbol_text(text)


def test_symbol_boxes_are_detected_without_hangul():
    assert _has_garbled_symbol_text("Hello ■■ " + "■" * 10)
    assert not _has_garbled_symbol_text("Hello 안녕하세요")


def test_installed_korean_pdf_is_reported_as_unsupported_encoding():
    pdf = Path(__file__).resolve().parents[1] / "data" / "uploads" / "1" / "Korean_Basic_Revision_Notes.pdf"
    if not pdf.exists():
        return
    try:
        extract_pdf_pages(pdf.read_bytes())
    except PDFValidationError as exc:
        assert "unsupported symbol/non-Unicode font" in str(exc)
    else:
        raise AssertionError("The known non-Unicode Korean PDF should be rejected clearly")
