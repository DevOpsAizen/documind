import pytest

from app.errors import AppError
from app.services.pdf_service import display_filename, extract_pdf


def test_reads_text_and_preserves_original_page_numbers(make_pdf):
    pdf = extract_pdf(
        make_pdf("First page", "", "Third page"), "report.PDF", max_pages=10, max_text_chars=200
    )
    assert pdf.page_count == 3
    assert [(page.number, page.text) for page in pdf.pages] == [
        (1, "First page"),
        (3, "Third page"),
    ]


@pytest.mark.parametrize(
    ("case", "error_code"),
    [
        ("not_pdf", "not_pdf"),
        ("wrong_extension", "not_pdf"),
        ("corrupted", "invalid_pdf"),
        ("blank", "no_text"),
        ("encrypted", "password_required"),
        ("page_limit", "too_many_pages"),
    ],
)
def test_rejects_unusable_files(make_pdf, case, error_code):
    files = {
        "not_pdf": lambda: (b"not a PDF", "fake.pdf"),
        "wrong_extension": lambda: (make_pdf("real PDF"), "report.txt"),
        "corrupted": lambda: (b"%PDF-1.7\nthis is damaged", "corrupted.pdf"),
        "blank": lambda: (make_pdf(""), "blank.pdf"),
        "encrypted": lambda: (make_pdf("Protected", password="example"), "protected.pdf"),
        "page_limit": lambda: (make_pdf("First", "Second"), "too-long.pdf"),
    }
    with pytest.raises(AppError) as error:
        extract_pdf(*files[case](), max_pages=1, max_text_chars=200)
    assert error.value.code == error_code


def test_limit_applies_to_text_across_pages(make_pdf):
    pdf_bytes = make_pdf("First page", "Second page")
    with pytest.raises(AppError) as error:
        extract_pdf(pdf_bytes, "report.pdf", max_pages=10, max_text_chars=15)
    assert (error.value.status, error.value.code) == (413, "too_much_text")


def test_display_filename_discards_path_and_control_characters():
    assert display_filename("..\\a-folder/note\r\n.pdf") == "note.pdf"
    assert display_filename(f"{'a' * 200}.pdf").endswith(".pdf")
