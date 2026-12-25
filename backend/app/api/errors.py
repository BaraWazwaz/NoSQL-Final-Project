from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from ..errors import AppError


def body(code: str, message: str, details: object = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details or {}}}


def add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status, content=body(exc.code, exc.message, exc.details))

    @app.exception_handler(ValidationError)  # a model built from form fields in a handler
    async def invalid(_: Request, exc: ValidationError):
        return JSONResponse(status_code=422, content=body("INVALID", str(exc.errors()[0]["msg"]), {"errors": exc.errors(include_url=False, include_context=False)}))
