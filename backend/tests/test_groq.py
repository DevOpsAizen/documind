from types import SimpleNamespace
from unittest.mock import MagicMock

import groq
import httpx
import pytest
from pydantic import SecretStr

from app.errors import AppError
from app.services.groq_service import GroqService


@pytest.fixture
def provider(workspace_settings):
    settings = workspace_settings.model_copy(update={"groq_api_key": SecretStr("test-key")})
    return GroqService(settings)


def test_health_probe_checks_only_the_configured_model_and_caches(provider, monkeypatch):
    factory = MagicMock()
    client = factory.return_value.__enter__.return_value
    client.models.retrieve.return_value = SimpleNamespace(active=True)
    monkeypatch.setattr(groq, "Groq", factory)

    assert provider.status() == "configured"
    factory.assert_not_called()
    assert provider.status(probe=True) == "reachable"
    assert provider.status(probe=True) == "reachable"
    client.models.retrieve.assert_called_once_with(provider.settings.groq_model)


@pytest.mark.parametrize(
    ("kind", "status", "code"),
    [
        ("authentication", 503, "groq_configuration_error"),
        ("rate", 429, "groq_rate_limit"),
        ("timeout", 504, "groq_timeout"),
        ("connection", 502, "groq_unavailable"),
    ],
)
def test_provider_errors_have_safe_messages(provider, monkeypatch, kind, status, code):
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    secret = "sensitive provider detail"
    errors = {
        "authentication": groq.AuthenticationError(
            secret, response=httpx.Response(401, request=request), body=None
        ),
        "rate": groq.RateLimitError(
            secret, response=httpx.Response(429, request=request), body=None
        ),
        "timeout": groq.APITimeoutError(request),
        "connection": groq.APIConnectionError(message=secret, request=request),
    }
    chat = MagicMock()
    chat.invoke.side_effect = errors[kind]
    monkeypatch.setattr(provider, "_chat", chat)

    with pytest.raises(AppError) as error:
        provider.complete("system", "data")
    assert (error.value.status, error.value.code) == (status, code)
    assert secret not in error.value.detail
