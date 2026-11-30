from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.services.pdf_service import ExtractedPdf


@dataclass(frozen=True, slots=True)
class Chunk:
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    text: str


class Chunker:
    def __init__(self, size: int, overlap: int):
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)

    def split(self, pdf: ExtractedPdf, document_id: str, filename: str) -> list[Chunk]:
        return [
            Chunk(f"{document_id}:{page.number}:{index}", document_id, filename, page.number, text)
            for page in pdf.pages
            for index, text in enumerate(self.splitter.split_text(page.text), start=1)
        ]
