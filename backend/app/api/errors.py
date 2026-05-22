"""Exception handlers globales: DomainError -> ErrorResponse + HTTP mapeado."""
import logging

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.domain.exceptions import DomainError
from app.domain.models import ErrorResponse

logger = logging.getLogger(__name__)


async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    body = ErrorResponse(
        error=exc.code,
        message=exc.message or exc.code,
        details=exc.details,
        request_id=request.headers.get("x-request-id"),
    ).model_dump(by_alias=True)
    return JSONResponse(status_code=exc.http_status, content=body)


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    body = ErrorResponse(
        error="INVALID_REQUEST",
        message="Request inválido — revise el cuerpo.",
        details={"errors": jsonable_encoder(exc.errors())},
        request_id=request.headers.get("x-request-id"),
    ).model_dump(by_alias=True)
    return JSONResponse(status_code=422, content=body)


async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error: %s", exc)
    body = ErrorResponse(
        error="INTERNAL_ERROR",
        message="Error inesperado del servidor",
        details={},
        request_id=request.headers.get("x-request-id"),
    ).model_dump(by_alias=True)
    return JSONResponse(status_code=500, content=body)
