import pytest
from pydantic import ValidationError

from app.config import Settings
from app.services.chunk_service import Chunker
from app.services.pdf_service import ExtractedPdf, PdfPage


def test_chunks_keep_overlap_ids_and_page_boundaries():
    text = "".join(chr(65 + number % 26) for number in range(310))
    pdf = ExtractedPdf(5, [PdfPage(2, text), PdfPage(5, "Final page")])
    chunks = Chunker(100, 20).split(pdf, "hash", "report.pdf")

    assert chunks[0].text[-20:] == chunks[1].text[:20]
    assert all(len(chunk.text) <= 100 for chunk in chunks)
    assert {chunk.document_id for chunk in chunks} == {"hash"}
    assert {chunk.document_name for chunk in chunks} == {"report.pdf"}
    assert len({chunk.chunk_id for chunk in chunks}) == len(chunks)
    assert chunks[0].chunk_id == "hash:2:1"
    assert chunks[-1].chunk_id == "hash:5:1" and chunks[-1].text == "Final page"


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValidationError, match="CHUNK_OVERLAP"):
        Settings(chunk_size=800, chunk_overlap=800)
