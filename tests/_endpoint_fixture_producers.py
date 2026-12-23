"""Decorator recipes that produce the producer-owned endpoint metadata fixtures."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import azure.functions as func
from pydantic import BaseModel

from azure_functions_validation import ValidationErrorResponse, validate_http


class Payload(BaseModel):
    name: str


def _v1_body_and_response() -> Any:
    @validate_http(body=Payload, response_model=Payload)
    def handler(req: func.HttpRequest, body: Payload) -> Payload:
        return body

    return handler


def _v2_problem_json_error() -> Any:
    @validate_http(
        body=Payload,
        response_model=Payload,
        error_formatter=lambda exc, status: {"title": "Invalid request"},
        validation_error_response=ValidationErrorResponse(
            status_code=400, media_type="application/problem+json"
        ),
    )
    def handler(req: func.HttpRequest, body: Payload) -> Payload:
        return body

    return handler


PRODUCERS: dict[str, Callable[[], Any]] = {
    "v1-body-and-response": _v1_body_and_response,
    "v2-problem-json-validation-error": _v2_problem_json_error,
}
