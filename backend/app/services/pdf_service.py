from dataclasses import dataclass

import pymupdf as fitz

from app.errors import AppError


@dataclass(frozen=True, slots=True)
class PdfPage:
    number: int
    text: str


@dataclass(frozen=True, slots=True)
class ExtractedPdf:
    page_count: int
    pages: list[PdfPage]


def display_filename(filename: str | None) -> str:
    basename = (filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(char for char in basename if char.isprintable()).strip()
    return name[:176] + name[-4:] if len(name) > 180 else name


def extract_pdf(data: bytes, filename: str, *, max_pages: int, max_text_chars: int) -> ExtractedPdf:
    if not filename.lower().endswith(".pdf") or b"%PDF-" not in data[:1024]:
        raise AppError(415, "not_pdf", "Only valid PDF files can be uploaded.")

    try:
        with fitz.open(stream=data, filetype="pdf") as document:
            if document.needs_pass:
                raise AppError(422, "password_required", "Remove the PDF password and try again.")
            if not document.is_pdf or document.is_repaired or not document.page_count:
                raise AppError(422, "invalid_pdf", "This PDF is damaged or has no pages.")
            if document.page_count > max_pages:
                raise AppError(413, "too_many_pages", f"PDFs must have at most {max_pages} pages.")

            pages = []
            characters = 0
            for number, page in enumerate(document, start=1):
                text = page.get_text("text", sort=True).strip()
                if text:
                    characters += len(text)
                    if characters > max_text_chars:
                        raise AppError(413, "too_much_text", "This PDF has too much text to index.")
                    pages.append(PdfPage(number=number, text=text))

            if not pages:
                raise AppError(
                    422,
                    "no_text",
                    "No selectable text was found. Run OCR on scanned PDFs before uploading.",
                )
            return ExtractedPdf(page_count=document.page_count, pages=pages)
    except (RuntimeError, ValueError) as exc:
        raise AppError(422, "invalid_pdf", "This PDF could not be read.") from exc
