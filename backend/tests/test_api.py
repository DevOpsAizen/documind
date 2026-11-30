import json
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.embedding_service import EmbeddingService
from app.services.groq_service import GroqService


@pytest.fixture
def client(workspace_settings, embeddings):
    with TestClient(create_app(workspace_settings, embeddings=embeddings)) as test_client:
        yield test_client


def test_upload_list_preview_and_delete(client, make_pdf):
    data = make_pdf("Cover", "The turbine produces 42 kilowatts.")
    response = client.post(
        "/api/documents/upload", files=[("files", ("report.pdf", data, "application/pdf"))]
    )
    assert response.status_code == 201, response.text
    (document,) = response.json()["documents"]
    route = f"/api/documents/{document['id']}"
    assert document["page_count"] == 2
    assert document["chunk_count"] == 2
    assert response.json()["errors"] == []
    assert client.get("/api/documents").json() == [document]

    preview = client.get(f"{route}/file")
    assert preview.content == data
    assert preview.headers["content-type"] == "application/pdf"
    assert preview.headers["content-disposition"] == 'inline; filename="report.pdf"'
    partial = client.get(f"{route}/file", headers={"Range": "bytes=0-4"})
    assert partial.status_code == 206
    assert partial.content == b"%PDF-"

    assert client.delete(route).status_code == 204
    assert client.get("/api/documents").json() == []
    assert client.get(f"{route}/file").status_code == 404
    assert client.delete(route).status_code == 404


def test_multiple_files_report_individual_failures_and_protect_duplicates(client, make_pdf):
    first = make_pdf("Turbine operations")
    response = client.post(
        "/api/documents/upload",
        files=[
            ("files", ("first.pdf", first, "application/pdf")),
            ("files", ("second.pdf", make_pdf("Coffee grinder"), "application/pdf")),
            ("files", ("fake.pdf", b"not PDF", "application/pdf")),
        ],
    )
    assert response.status_code == 207
    assert [doc["name"] for doc in response.json()["documents"]] == ["first.pdf", "second.pdf"]
    assert response.json()["errors"][0]["code"] == "not_pdf"

    duplicate = client.post("/api/documents/upload", files={"files": ("renamed.pdf", first)})
    assert duplicate.status_code == 409
    assert duplicate.json()["errors"][0]["code"] == "duplicate_document"
    assert len(client.get("/api/documents").json()) == 2


def test_limits_and_request_validation(client):
    oversized = client.post(
        "/api/documents/upload", files={"files": ("large.pdf", b"x" * (1024 * 1024 + 1))}
    )
    assert oversized.status_code == 413
    assert oversized.json()["errors"][0]["code"] == "file_too_large"
    assert client.post("/api/documents/upload").status_code == 422
    invalid = client.post("/api/chat", json={"question": "  \n  "})
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "invalid_request"
    assert client.delete("/api/documents/not-an-id").status_code == 422


@pytest.mark.parametrize("streamed", [False, True])
def test_combined_upload_size_is_bounded(client, streamed):
    limit = 8 * 1024 * 1024 + 65536
    headers = {"Content-Type": "multipart/form-data; boundary=test-boundary"}
    if streamed:

        def body():
            yield (
                b"--test-boundary\r\n"
                b'Content-Disposition: form-data; name="files"; filename="a.pdf"\r\n\r\n'
            )
            for _ in range(9):
                yield b"x" * (1024 * 1024)
            yield b"\r\n--test-boundary--\r\n"

        content = body()
    else:
        headers["Content-Length"] = str(limit + 1)
        content = b""

    response = client.post("/api/documents/upload", content=content, headers=headers)
    assert response.status_code == 413, response.text
    assert response.json()["code"] == "upload_too_large"
    assert client.get("/api/documents").json() == []


def test_batch_file_count_is_bounded(client):
    files = [("files", (f"report{number}.pdf", b"anything")) for number in range(9)]
    result = client.post("/api/documents/upload", files=files)
    assert (result.status_code, result.json()["code"]) == (413, "too_many_files")


def test_storage_startup_failure_is_reported_without_filesystem_details(workspace_settings):
    blocked = workspace_settings.upload_directory
    blocked.write_text("not a directory", encoding="utf-8")

    with TestClient(create_app(workspace_settings)) as client:
        health = client.get("/api/health").json()
        assert (health["status"], health["storage"]) == ("degraded", "unavailable")
        result = client.get("/api/documents")
        assert (result.status_code, result.json()["code"]) == (503, "storage_unavailable")
        assert str(blocked) not in result.text


def test_encoder_failure_keeps_pdf_unpublished(workspace_settings, make_pdf):
    encoder = EmbeddingService(Mock(side_effect=RuntimeError("sensitive local path")))
    with TestClient(create_app(workspace_settings, embeddings=encoder)) as client:
        files = {"files": ("test.pdf", make_pdf("Text"))}
        upload = client.post("/api/documents/upload", files=files)
        assert upload.status_code == 503
        assert upload.json()["errors"][0]["code"] == "embedding_unavailable"
        assert "sensitive local path" not in upload.text
        assert client.get("/api/health").json()["embeddings"] == "unavailable"
        assert client.get("/api/documents").json() == []


def test_health_and_chat_without_a_key(client, make_pdf):
    result = client.get("/api/health?probe=true").json()
    assert result["status"] == "degraded"
    assert result["storage"] == "ready"
    assert result["embeddings"] == "idle"
    assert result["groq"] == "not_configured"
    assert result["model"] is None

    empty = client.post("/api/chat", json={"question": "What does the turbine produce?"})
    assert (empty.status_code, empty.json()["code"]) == (409, "no_documents")
    client.post("/api/documents/upload", files={"files": ("turbine.pdf", make_pdf("The turbine."))})
    missing_key = client.post("/api/chat", json={"question": "What does the turbine produce?"})
    assert (missing_key.status_code, missing_key.json()["code"]) == (503, "groq_not_configured")


def test_chat_api_with_mock_provider(workspace_settings, embeddings, make_pdf):
    groq = Mock(spec=GroqService)
    groq.status.return_value = "reachable"
    groq.complete.return_value = json.dumps(
        {
            "answer": "Its output is 42 kilowatts.",
            "citations": [{"source_id": 1, "quote": "42 kilowatts"}],
        }
    )
    app = create_app(workspace_settings, embeddings=embeddings, groq_service=groq)
    with TestClient(app) as client:
        data = make_pdf("", "The turbine produces 42 kilowatts.")
        uploaded = client.post("/api/documents/upload", files={"files": ("turbine.pdf", data)})
        document_id = uploaded.json()["documents"][0]["id"]
        reply = client.post("/api/chat", json={"question": "  What is the turbine output?  "})

        assert reply.status_code == 200
        body = reply.json()
        assert body["answer"] == "Its output is 42 kilowatts."
        assert body["sources"][0] == {
            "document_id": document_id,
            "document_name": "turbine.pdf",
            "page_number": 2,
            "chunk_id": f"{document_id}:2:1",
            "snippet": "42 kilowatts",
        }
        payload = json.loads(groq.complete.call_args.args[1])
        assert payload["question"] == "What is the turbine output?"
        assert client.get("/api/health?probe=true").json()["status"] == "ok"
