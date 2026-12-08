"""Reusable policy settings shared across ``validate_http`` handlers."""

from __future__ import annotations

from collections.abc import Callable
from types import MappingProxyType
from typing import Any, TypedDict, Unpack

from .adapter import ValidationAdapter
from .decorator import validate_http
from .errors import ErrorFormatter
from .responses import ValidationErrorResponse


class SharedOptions(TypedDict, total=False):
    """Policy options that can be shared by several handlers.

    Request sources (``body``, ``query``, ``query_params``, ``path``, ``headers``)
    and ``response_model`` describe one endpoint and are therefore not shareable;
    the deprecated ``request_model`` alias is excluded as well.
    """

    adapter: ValidationAdapter | None
    error_formatter: ErrorFormatter | None
    validation_error_response: ValidationErrorResponse | None
    expose_internal_errors: bool
    status_code: int
    legacy_loc: bool
    response_by_alias: bool
    response_exclude_none: bool
    response_exclude_unset: bool
    max_body_bytes: int | None
    require_json_content_type: bool
    aggregate_validation_errors: bool


_SHARED_NAMES = frozenset(SharedOptions.__annotations__)


class ValidationSettings:
    """Immutable bundle of ``validate_http`` policy options.

    Only options passed explicitly are recorded. An endpoint that passes an
    option to :meth:`validate_http` overrides the shared value, even when the
    endpoint value is ``None``, ``False`` or ``0``; an option the endpoint omits
    keeps the shared value, and one neither side sets keeps the
    ``validate_http`` default.

    Values are validated by ``validate_http`` when a handler is decorated, not
    when the settings are created, so a mistake in shared settings surfaces at
    the first decorated endpoint.

    Example:
        >>> api = ValidationSettings(max_body_bytes=1_000_000, aggregate_validation_errors=True)
        >>> decorator = api.validate_http(max_body_bytes=None)  # this endpoint: no limit
    """

    __slots__ = ("_options",)
    _options: MappingProxyType[str, Any]

    def __init__(self, **options: Unpack[SharedOptions]) -> None:
        unknown = sorted(set(options) - _SHARED_NAMES)
        if unknown:
            raise TypeError(
                f"ValidationSettings got unsupported option(s) {unknown}; "
                f"shareable options are {sorted(_SHARED_NAMES)}. Per-endpoint models such "
                "as body, query, path, headers and response_model belong on validate_http()."
            )
        object.__setattr__(self, "_options", MappingProxyType(dict(options)))

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("ValidationSettings is immutable")

    @property
    def options(self) -> MappingProxyType[str, Any]:
        """Read-only view of the explicitly configured options."""
        return self._options

    def with_options(self, **overrides: Unpack[SharedOptions]) -> ValidationSettings:
        """Return new settings with *overrides* applied on top of these."""
        return ValidationSettings(**{**self._options, **overrides})

    def validate_http(
        self,
        *,
        body: Any = None,
        query: Any = None,
        query_params: Any = None,
        path: Any = None,
        headers: Any = None,
        request_model: Any = None,
        response_model: Any = None,
        **overrides: Unpack[SharedOptions],
    ) -> Callable[..., Any]:
        """Build a ``validate_http`` decorator using these settings.

        Accepts the per-endpoint models plus any shareable option as an
        override; see the class docstring for precedence.
        """
        return validate_http(
            body=body,
            query=query,
            query_params=query_params,
            path=path,
            headers=headers,
            request_model=request_model,
            response_model=response_model,
            **{**self._options, **overrides},
        )

    def __repr__(self) -> str:
        return f"ValidationSettings({', '.join(f'{k}={v!r}' for k, v in self._options.items())})"
