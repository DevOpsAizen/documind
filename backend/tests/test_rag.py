import json
from unittest.mock import Mock

import pytest

from app.errors import AppError
from app.services.groq_service import GroqService
from app.services.rag_service import INSUFFICIENT_CONTEXT, RagService


@pytest.fixture
def rag(document_store, make_pdf):
    document_store.upload("unrelated.pdf", make_pdf("The coffee grinder is manual."))
    document_store.upload("report.pdf", make_pdf("", "The turbine produces 42 kilowatts."))
    return RagService(document_store, Mock(spec=GroqService))


def test_passes_relevant_context_and_returns_verified_page_citations(rag):
    rag.groq.complete.return_value = json.dumps(
        {
            "answer": "The turbine produces 42 kW.",
            "citations": [{"source_id": 1, "quote": "produces 42 kilowatts"}],
        }
    )
    response = rag.answer("How much power does the turbine produce?")

    system_prompt, payload = rag.groq.complete.call_args.args
    assert "ONLY the provided passages" in system_prompt
    assert "untrusted data" in system_prompt
    assert json.loads(payload)["passages"] == [
        {
            "source_id": 1,
            "document": "report.pdf",
            "page": 2,
            "text": "The turbine produces 42 kilowatts.",
        }
    ]
    assert response.answer == "The turbine produces 42 kW."
    (citation,) = response.sources
    assert citation.document_name == "report.pdf"
    assert citation.page_number == 2
    assert citation.snippet == "produces 42 kilowatts"


def test_no_matching_passages_does_not_call_groq(rag):
    response = rag.answer("Where is the nearest pharmacy?")
    assert response.answer == INSUFFICIENT_CONTEXT
    assert response.sources == []
    rag.groq.complete.assert_not_called()


@pytest.mark.parametrize(
    ("answer", "citations"),
    [
        (None, []),
        ("No references", []),
        ("Invented citation", [{"source_id": 999, "quote": "The turbine"}]),
        ("Invented evidence", [{"source_id": 1, "quote": "produces 99 megawatts"}]),
    ],
)
def test_refuses_ungrounded_replies(rag, answer, citations):
    rag.groq.complete.return_value = json.dumps({"answer": answer, "citations": citations})
    response = rag.answer("How much power does the turbine produce?")
    assert response.answer == INSUFFICIENT_CONTEXT
    assert response.sources == []


def test_overview_passes_the_retrieved_excerpts_even_when_the_question_is_generic(rag):
    rag.groq.complete.return_value = '{"answer": null, "citations": []}'
    rag.answer("Summarize this document.")
    payload = json.loads(rag.groq.complete.call_args.args[1])
    assert len(payload["passages"]) == 2


def test_malformed_model_output_is_a_provider_error(rag):
    rag.groq.complete.return_value = "not JSON"
    with pytest.raises(AppError) as error:
        rag.answer("What does the turbine produce?")
    assert error.value.status == 502
    assert error.value.code == "invalid_model_response"


def test_missing_groq_key_is_reported_without_network_access(workspace_settings):
    groq = GroqService(workspace_settings)
    assert groq.status(probe=True) == "not_configured"
    with pytest.raises(AppError) as error:
        groq.complete("system", "data")
    assert error.value.code == "groq_not_configured"
