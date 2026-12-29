"""PDF text extraction and chunking."""

from __future__ import annotations

import io
import re

from pypdf import PdfReader


class PDFValidationError(ValueError):
    """Raised when an uploaded PDF cannot be processed."""


def _uses_non_unicode_symbol_font(page) -> bool:
    """Return whether page text fonts are symbol fonts without Unicode maps."""
    try:
        fonts = page["/Resources"]["/Font"]
    except (KeyError, TypeError):
        return False

    for font_ref in fonts.values():
        font = font_ref.get_object()
        base_font = str(font.get("/BaseFont", ""))
        subtype = str(font.get("/Subtype", ""))
        if (
            "ZapfDingbats" in base_font
            or "Symbol" in base_font
            or subtype in ("/Type3", "Type3")
        ) and font.get("/ToUnicode") is None:
            return True
    return False


def _contains_hangul(text: str) -> bool:
    return any("\uac00" <= char <= "\ud7a3" for char in text)


def _has_garbled_symbol_text(text: str) -> bool:
    if _contains_hangul(text):
        return False
    boxes = text.count("\ufffd") + text.count("\u25a0") + text.count("\u25aa")
    return boxes >= 10


def extract_pdf_pages(pdf_bytes: bytes) -> list[dict]:
    """Extract non-empty text from each PDF page."""
    if not pdf_bytes:
        raise PDFValidationError("The uploaded PDF is empty.")

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise PDFValidationError("Encrypted PDFs are not supported.") from exc
        if len(reader.pages) == 0:
            raise PDFValidationError("The PDF contains no pages.")

        pages = []
        for page_number, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception as exc:
                raise PDFValidationError(
                    f"Text could not be extracted from page {page_number}."
                ) from exc
            if _has_garbled_symbol_text(text) and _uses_non_unicode_symbol_font(page):
                raise PDFValidationError(
                    "This PDF's Korean text layer uses an unsupported symbol/non-Unicode font "
                    "and cannot be converted to Korean text reliably. Re-export or scan/save "
                    "the PDF with embedded Unicode Korean fonts (or OCR), then upload again."
                )
            cleaned = re.sub(r"\s+", " ", text).strip()
            pages.append({"page_number": page_number, "text": cleaned})

        if not any(page["text"] for page in pages):
            raise PDFValidationError(
                "The PDF contains no extractable text. Scanned/image-only PDFs are not supported."
            )
        return pages
    except PDFValidationError:
        raise
    except Exception as exc:
        raise PDFValidationError("The uploaded file is not a valid readable PDF.") from exc


def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text on word/sentence-friendly boundaries with overlap."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size.")

    text = re.sub(r"\s+", " ", (text or "")).strip()
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            window = text[start:end]
            sentence_break = max(
                window.rfind(". "),
                window.rfind("? "),
                window.rfind("! "),
            )
            word_break = window.rfind(" ")
            preferred = sentence_break + 1 if sentence_break >= 0 else word_break
            if preferred >= int(chunk_size * 0.5):
                end = start + preferred + (1 if sentence_break >= 0 else 0)

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks


def chunk_pdf_pages(
    pages: list[dict],
    document_id: int,
    document_name: str,
    chunk_size: int,
    overlap: int,
) -> list[dict]:
    """Create chunks while retaining source document and page metadata."""
    chunks = []
    for page in pages:
        for page_index, text in enumerate(
            split_text(page["text"], chunk_size, overlap), start=1
        ):
            chunks.append(
                {
                    "document_id": document_id,
                    "document_name": document_name,
                    "page_number": page["page_number"],
                    "chunk_id": f"{document_id}-p{page['page_number']}-c{page_index}",
                    "chunk_index": len(chunks),
                    "text": text,
                }
            )
    return chunks
