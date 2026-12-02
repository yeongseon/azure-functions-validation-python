"""azure-functions-validation package."""

from .adapter import PydanticAdapter, ValidationAdapter
from .decorator import validate_http
from .errors import (
    AdapterValidationError,
    AggregatedValidationError,
    ErrorFormatter,
    HttpError,
    InternalServerError,
    MalformedRequestError,
    PayloadTooLargeError,
    ResponseValidationError,
    SerializationError,
    UnsupportedMediaTypeError,
)
from .responses import ErrorResponseSpec, ResponseSpec, ValidationErrorResponse
from .settings import ValidationSettings
from .testing import AdapterConformanceTests

__all__ = [
    "__version__",
    "validate_http",
    "ValidationSettings",
    "ResponseValidationError",
    "SerializationError",
    "ErrorFormatter",
    "ErrorResponseSpec",
    "ResponseSpec",
    "ValidationErrorResponse",
    "ValidationAdapter",
    "PydanticAdapter",
    "HttpError",
    "InternalServerError",
    "MalformedRequestError",
    "PayloadTooLargeError",
    "UnsupportedMediaTypeError",
    "AdapterValidationError",
    "AggregatedValidationError",
    "AdapterConformanceTests",
]

__version__ = "0.18.0"
