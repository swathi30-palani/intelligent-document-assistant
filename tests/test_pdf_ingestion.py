"""PDF extraction and chunking tests."""

from src.ingestion import (
    PDFValidationError,
    chunk_pdf_pages,
    extract_pdf_pages,
    split_text,
)


def minimal_pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(pdf)


def test_extract_pdf_page_and_invalid_empty():
    pages = extract_pdf_pages(minimal_pdf("Hello PDF phase"))
    assert len(pages) == 1
    assert pages[0]["page_number"] == 1
    assert "Hello PDF phase" in pages[0]["text"]

    try:
        extract_pdf_pages(b"not a pdf")
        assert False, "invalid PDF should be rejected"
    except PDFValidationError:
        pass


def test_chunks_preserve_page_and_document_metadata():
    pages = extract_pdf_pages(minimal_pdf("One two three four five"))
    chunks = chunk_pdf_pages(pages, 42, "sample.pdf", 10, 2)

    assert chunks
    assert all(chunk["document_id"] == 42 for chunk in chunks)
    assert all(chunk["document_name"] == "sample.pdf" for chunk in chunks)
    assert all(chunk["page_number"] == 1 for chunk in chunks)
    assert all(chunk["chunk_id"].startswith("42-p1-c") for chunk in chunks)


def test_split_text_overlap_and_empty():
    chunks = split_text("abcdefghij klmnop", 8, 2)
    assert chunks
    assert all(chunks)
    assert split_text("", 8, 2) == []
