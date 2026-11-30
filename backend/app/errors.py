class AppError(Exception):
    def __init__(self, status: int, code: str, detail: str):
        super().__init__(detail)
        self.status = status
        self.code = code
        self.detail = detail


def storage_unavailable() -> AppError:
    return AppError(503, "storage_unavailable", "Document storage is unavailable. Please retry.")
