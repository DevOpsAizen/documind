from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest

from app.errors import AppError, storage_unavailable
from app.services.document_service import DocumentService


def test_index_reopens_with_pdf_metadata_and_only_deletes_matching_document(
    workspace_settings, embeddings, make_pdf
):
    with closing(DocumentService(workspace_settings, embeddings)) as store:
        data = make_pdf("", "The turbine produces 42 kilowatts.")
        first = store.upload("report.pdf", data)
        second = store.upload("report.pdf", make_pdf("The coffee grinder is manual."))
        assert store.vectors.count() == 2

    with closing(DocumentService(workspace_settings, embeddings)) as store:
        assert {doc.id for doc in store.catalog.list_ready()} == {first.id, second.id}
        assert store.file(first.id)[1].read_bytes() == data
        results = store.vectors.search([1, 0, 0], [first.id, second.id], limit=5)
        assert results[0].chunk.document_id == first.id
        assert results[0].chunk.page_number == 2
        assert results[0].chunk.document_name == "report.pdf"
        assert results[0].distance == pytest.approx(0)

        store.delete(first.id)
        assert store.vectors.count() == 1
        assert not (workspace_settings.upload_directory / f"{first.id}.pdf").exists()
        assert store.vectors.search([1, 0, 0], [first.id], limit=5) == []
        remaining = store.vectors.search([0, 1, 0], [second.id], limit=5)
        assert remaining[0].chunk.document_id == second.id
        assert store.catalog.list_ready() == [second]


def test_duplicate_bytes_do_not_trigger_embedding(document_store, encoder, make_pdf):
    data = make_pdf("A turbine test.")
    document_store.upload("report.pdf", data)

    with pytest.raises(AppError) as error:
        document_store.upload("renamed.pdf", data)
    assert error.value.code == "duplicate_document"
    assert len(encoder.calls) == 1
    assert document_store.vectors.count() == 1


def test_concurrent_duplicates_are_only_indexed_once(document_store, encoder, make_pdf):
    data = make_pdf("A turbine test.")

    def upload(name):
        try:
            document_store.upload(name, data)
            return "created"
        except AppError as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = set(pool.map(upload, ["first.pdf", "second.pdf"]))
    assert outcomes == {"created", "duplicate_document"}
    assert document_store.vectors.count() == 1
    assert len(encoder.calls) == 1


def test_failed_index_write_is_rolled_back(document_store, make_pdf, monkeypatch):
    add = document_store.vectors.add

    def partially_write(*args):
        add(*args)
        raise storage_unavailable()

    monkeypatch.setattr(document_store.vectors, "add", partially_write)
    with pytest.raises(AppError) as error:
        document_store.upload("report.pdf", make_pdf("This upload fails."))
    assert error.value.code == "storage_unavailable"
    assert document_store.catalog.list_ready() == []
    assert document_store.catalog.ids(ready=False) == []
    assert document_store.vectors.count() == 0
    assert list(document_store.settings.upload_directory.iterdir()) == []


def test_restart_finishes_interrupted_deletion(workspace_settings, embeddings, make_pdf):
    with closing(DocumentService(workspace_settings, embeddings)) as store:
        document = store.upload("report.pdf", make_pdf("A turbine test."))
        store.catalog.set_ready(document.id, False)
        assert store.catalog.list_ready() == []

    with closing(DocumentService(workspace_settings, embeddings)) as store:
        assert store.vectors.count() == 0
        assert store.catalog.get(document.id) is None
        assert list(workspace_settings.upload_directory.iterdir()) == []
