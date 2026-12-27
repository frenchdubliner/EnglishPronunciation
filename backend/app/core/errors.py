from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.contracts.common import ErrorResponse


class AppError(Exception):
    """Raise from services; converted to an ErrorResponse at the HTTP boundary."""

    status_code = 400
    code = "bad_request"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotAuthenticatedError(AppError):
    status_code = 401
    code = "not_authenticated"


class InvalidLinkError(AppError):
    code = "invalid_link"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class PayloadTooLargeError(AppError):
    status_code = 413
    code = "payload_too_large"


def _response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(ErrorResponse(code=code, message=message).model_dump(), status)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return _response(exc.status_code, exc.code, exc.message)

    # Scaffold stubs raise NotImplementedError. Remove once every service is implemented.
    @app.exception_handler(NotImplementedError)
    def handle_stub(_: Request, exc: NotImplementedError) -> JSONResponse:
        return _response(501, "not_implemented", str(exc) or "Not implemented yet")
