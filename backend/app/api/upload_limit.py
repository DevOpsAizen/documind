from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.formparsers import MultiPartException
from starlette.types import ASGIApp, Message, Receive, Scope, Send


def combined_size_error() -> JSONResponse:
    return JSONResponse(
        status_code=413,
        content={
            "code": "upload_too_large",
            "detail": "The upload exceeds the combined size limit. Send fewer PDFs at once.",
        },
    )


class UploadBodyLimit:
    def __init__(self, app: ASGIApp, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        path = scope["path"].removeprefix(scope.get("root_path", "")).rstrip("/")
        if path != "/api/documents/upload":
            await self.app(scope, receive, send)
            return

        length = Headers(scope=scope).get("content-length", "")
        try:
            too_large = int(length) > self.max_bytes
        except ValueError:
            too_large = False
        if too_large:
            await combined_size_error()(scope, receive, send)
            return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    scope.setdefault("state", {})["upload_limit_exceeded"] = True
                    # Starlette closes any partially spooled files on a multipart error.
                    raise MultiPartException("Upload size limit exceeded")
            return message

        await self.app(scope, limited_receive, send)
