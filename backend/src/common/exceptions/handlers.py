"""Custom domain exceptions and FastAPI global exception handlers."""

from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from common.logging import logger
from common.schemas import ErrorDetail, ErrorResponse


class WebGenBenchError(Exception):
    """Base domain exception cho toàn bộ WebGenBench Backend."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "DOMAIN_ERROR",
        status_code: int = 400,
        detail: Optional[Any] = None,
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.detail = detail


class ResourceNotFoundError(WebGenBenchError):
    def __init__(self, message: str, detail: Optional[Any] = None):
        super().__init__(message, code="NOT_FOUND", status_code=404, detail=detail)


class ResourceConflictError(WebGenBenchError):
    def __init__(self, message: str, detail: Optional[Any] = None):
        super().__init__(message, code="CONFLICT", status_code=409, detail=detail)


class JobBusyError(WebGenBenchError):
    def __init__(self, message: str, detail: Optional[Any] = None):
        super().__init__(message, code="AUTOMATION_BUSY", status_code=409, detail=detail)


class DomainValidationError(WebGenBenchError):
    def __init__(self, message: str, detail: Optional[Any] = None):
        super().__init__(message, code="VALIDATION_ERROR", status_code=400, detail=detail)


class PathSecurityError(WebGenBenchError):
    def __init__(self, message: str = "Đường dẫn không hợp lệ.", detail: Optional[Any] = None):
        super().__init__(message, code="PATH_SECURITY_ERROR", status_code=400, detail=detail)


def register_exception_handlers(app: FastAPI) -> None:
    """Đăng ký các FastAPI exception handlers chuẩn hóa trả về ErrorResponse."""

    @app.exception_handler(WebGenBenchError)
    async def _domain_error_handler(_request: Request, exc: WebGenBenchError) -> JSONResponse:
        payload = ErrorResponse(
            error=ErrorDetail(code=exc.code, message=exc.message, detail=exc.detail)
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(HTTPException)
    async def _http_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        msg = exc.detail if isinstance(exc.detail, str) else "Yêu cầu HTTP không hợp lệ."
        payload = ErrorResponse(
            error=ErrorDetail(code=f"HTTP_{exc.status_code}", message=msg, detail=exc.detail)
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(RequestValidationError)
    async def _validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        payload = ErrorResponse(
            error=ErrorDetail(
                code="REQUEST_VALIDATION_ERROR",
                message="Dữ liệu đầu vào không đúng định dạng.",
                detail=exc.errors(),
            )
        )
        return JSONResponse(status_code=422, content=payload.model_dump())

    @app.exception_handler(Exception)
    async def _unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception(f"Unhandled backend exception: {exc}")
        payload = ErrorResponse(
            error=ErrorDetail(
                code="INTERNAL_SERVER_ERROR",
                message="Đã xảy ra lỗi nội bộ máy chủ.",
                detail=str(exc),
            )
        )
        return JSONResponse(status_code=500, content=payload.model_dump())
