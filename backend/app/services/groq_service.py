import logging
from threading import Lock
from time import monotonic

import groq
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.config import Settings
from app.errors import AppError
from app.schemas import GroqStatus

logger = logging.getLogger(__name__)


class GroqService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._probe_lock = Lock()
        self._probe: tuple[float, GroqStatus] | None = None
        self._chat = None
        if settings.groq_configured:
            is_gpt_oss = settings.groq_model.startswith("openai/gpt-oss-")
            self._chat = ChatGroq(
                api_key=settings.groq_api_key.get_secret_value().strip(),
                model=settings.groq_model,
                temperature=0,
                max_tokens=2000,
                timeout=30,
                max_retries=0,
                **({"reasoning_effort": "low"} if is_gpt_oss else {}),
            ).bind(response_format={"type": "json_object"})

    def status(self, probe: bool = False) -> GroqStatus:
        if self._chat is None:
            return "not_configured"
        if not probe:
            return "configured"

        with self._probe_lock:
            if self._probe and monotonic() - self._probe[0] < 60:
                return self._probe[1]
            try:
                with groq.Groq(
                    api_key=self.settings.groq_api_key.get_secret_value().strip(),
                    max_retries=0,
                    timeout=4,
                ) as client:
                    model = client.models.retrieve(self.settings.groq_model)
                status: GroqStatus = "unavailable" if model.active is False else "reachable"
            except groq.APIError as exc:
                logger.warning("Groq model check failed (%s)", type(exc).__name__)
                status = "unavailable"
            self._probe = (monotonic(), status)
            return status

    def complete(self, system: str, data: str) -> str:
        if self._chat is None:
            raise AppError(
                503, "groq_not_configured", "Set GROQ_API_KEY in the backend to enable answers."
            )
        try:
            reply = self._chat.invoke([SystemMessage(content=system), HumanMessage(content=data)])
        except (groq.AuthenticationError, groq.PermissionDeniedError, groq.NotFoundError) as exc:
            raise AppError(
                503, "groq_configuration_error", "Check the Groq API key and model on the server."
            ) from exc
        except groq.RateLimitError as exc:
            raise AppError(429, "groq_rate_limit", "Groq is busy. Please retry shortly.") from exc
        except groq.APITimeoutError as exc:
            raise AppError(504, "groq_timeout", "Groq timed out. Please retry.") from exc
        except Exception as exc:
            logger.warning("Groq completion failed (%s)", type(exc).__name__)
            raise AppError(502, "groq_unavailable", "Groq couldn't answer right now.") from exc

        if not isinstance(reply.content, str):
            raise AppError(502, "invalid_model_response", "Groq returned an unreadable answer.")
        return reply.content
