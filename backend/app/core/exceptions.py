"""Consistent API error handling."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [{"location": list(error["loc"]), "message": error["msg"]} for error in exc.errors()]
    return JSONResponse(
        status_code=422, content={"error": {"code": "validation_error", "details": details}}
    )


async def http_error_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={"error": {"code": "http_error", "message": detail}},
    )


async def unexpected_error_handler(_: Request, __: Exception) -> JSONResponse:
    # Avoid putting exception text, which may contain secrets or user data, in logs.
    import logging

    logging.getLogger(__name__).error("Unhandled request error")
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "internal_error", "message": "Internal server error"}},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
