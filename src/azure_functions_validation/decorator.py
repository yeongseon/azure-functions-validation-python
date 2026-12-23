"""Core decorator for HTTP request/response validation."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import inspect
import sys
import types
from typing import Any, get_type_hints
import warnings

from pydantic import TypeAdapter

from ._endpoint import build_endpoint_metadata, set_endpoint_metadata
from ._metadata import METADATA_ATTR, ValidationMetadata, set_validation_metadata
from ._metadata_helpers import SAFE_IDENTITY_ATTRS, copy_identity_attrs
from ._query_params import build_query_params
from ._response_transport import json_media_type, validation_status
from .adapter import PydanticAdapter, ValidationAdapter
from .errors import ErrorFormatter
from .pipeline import PipelineConfig, run_pipeline, run_pipeline_async
from .responses import ValidationErrorResponse

try:  # pragma: no cover - exercised indirectly; import guard for SDK variance
    from azure.functions.decorators.function_app import (
        FunctionBuilder as _FunctionBuilder,
    )
except ImportError:  # pragma: no cover - defensive; azure-functions is required
    _FunctionBuilder = None  # type: ignore[assignment,misc]


def validate_http(
    *,
    body: Any = None,
    query: Any = None,
    query_params: Mapping[str, Any] | None = None,
    path: Any = None,
    headers: Any = None,
    request_model: Any = None,
    response_model: Any = None,
    adapter: ValidationAdapter | None = None,
    error_formatter: ErrorFormatter | None = None,
    validation_error_response: ValidationErrorResponse | None = None,
    expose_internal_errors: bool = False,
    status_code: int = 200,
    legacy_loc: bool = False,
    response_by_alias: bool = True,
    response_exclude_none: bool = False,
    response_exclude_unset: bool = False,
    max_body_bytes: int | None = None,
    require_json_content_type: bool = False,
    aggregate_validation_errors: bool = False,
) -> Callable[..., Any]:
    """Decorator for validating HTTP request inputs and response outputs.

    Args:
        body: Pydantic model for request body validation.
        query: Pydantic model for query parameter validation.
        query_params: Explicit Pydantic annotations keyed by keyword-only handler
            names. Uses handler defaults or Annotated defaults (never both),
            otherwise requires input. Empty mappings are ignored. Nonempty
            declarations require PydanticAdapter and cannot accompany query.
        path: Pydantic model for path parameter validation.
        headers: Pydantic model for header validation.
        request_model: Deprecated shorthand alias for *body*. Use ``body`` instead;
            passing ``request_model`` emits a ``DeprecationWarning``.
        response_model: Pydantic model for response validation.
        adapter: Custom validation adapter (defaults to ``PydanticAdapter``).
        error_formatter: Per-handler custom error formatter.
        validation_error_response: Fixed request-validation status, JSON media type,
            and optional Pydantic error model. Formatters still receive status 422.
        expose_internal_errors: Unsafe opt-in that passes original server-side
            exceptions to *error_formatter*. Defaults to ``False`` so custom
            formatters receive a sanitized ``InternalServerError`` for 5xx errors.
        status_code: HTTP status code for successful responses (default 200).
            Use e.g. ``status_code=201`` for creation endpoints.
        legacy_loc: When ``True``, error ``loc`` values omit the leading
            input-source segment (``["email"]`` instead of ``["body", "email"]``).
            A one-cycle migration escape hatch; ignored when a custom *adapter*
            is supplied (configure that adapter directly).
        response_by_alias: Serialize validated responses using field aliases.
        response_exclude_none: Exclude fields whose value is ``None`` from
            validated responses.
        response_exclude_unset: Exclude fields that were not explicitly set from
            validated responses.
        max_body_bytes: Maximum accepted request-body size in bytes. Disabled by default.
        require_json_content_type: Require a JSON media type for non-empty configured bodies.
        aggregate_validation_errors: Collect validation errors from every configured
            request source into one 422 response. Defaults to fail-fast behavior.

    Returns:
        A decorator that wraps the handler with validation logic.
    """
    validation_error_response, error_type_adapter = _check_validation_error_response(
        validation_error_response, error_formatter
    )
    declarations = _check_request_options(
        expose_internal_errors=expose_internal_errors,
        query=query,
        query_params=query_params,
        adapter=adapter,
        max_body_bytes=max_body_bytes,
        require_json_content_type=require_json_content_type,
        aggregate_validation_errors=aggregate_validation_errors,
        response_model=response_model,
        response_serialization=(response_by_alias, response_exclude_none, response_exclude_unset),
    )

    # Handle request_model shorthand
    if request_model is not None:
        warnings.warn(
            "The 'request_model' parameter of validate_http() is deprecated in favor "
            "of 'body' and will be removed in a future release. See "
            "https://github.com/yeongseon/azure-functions-validation-python/issues/223.",
            DeprecationWarning,
            stacklevel=2,
        )
        if any([body, query, path, headers]):
            raise ValueError("Cannot use request_model together with body/query/path/headers")
        body = request_model

    # Use default adapter if none provided
    default_adapter = adapter is None
    if adapter is None:
        adapter = PydanticAdapter(legacy_loc=legacy_loc)

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        if _is_function_builder(func):
            raise RuntimeError(
                "@validate_http received an Azure Functions FunctionBuilder instead of "
                "your handler, which means it was applied ABOVE a binding decorator "
                "(e.g. @app.route). Validation is NOT active in this order and no "
                "endpoint metadata is emitted. Place @validate_http BELOW the binding "
                "decorator (innermost) so it wraps the handler directly."
            )

        # Cross-repo decorator-order guard (azure-functions-logging#310).
        if _has_logging_metadata(func):
            warnings.warn(
                "@validate_http is applied ABOVE @with_context (from "
                "azure-functions-logging). In this order, validation error "
                "responses (e.g. 4xx) are produced before @with_context runs, so "
                "they are logged WITHOUT correlation context. Place @with_context "
                "ABOVE @validate_http (outermost, just under @app.route) so it "
                "wraps the validated handler.",
                RuntimeWarning,
                stacklevel=2,
            )

        _reject_pydantic_v1_models(
            (
                ("body", body),
                ("query", query),
                ("path", path),
                ("headers", headers),
                ("request_model", request_model),
                ("response_model", response_model),
            )
        )

        is_async = inspect.iscoroutinefunction(func)

        if default_adapter and isinstance(adapter, PydanticAdapter) and body is not None:
            try:
                adapter._prepared_body = (body, TypeAdapter(body))
            except Exception:
                adapter._prepared_body = None

        func_sig = inspect.signature(func)
        func_params = func_sig.parameters

        request_param_name = _find_request_param(func, func_params)
        query_params_model, query_param_names = (
            build_query_params(func, declarations, request_param_name)
            if declarations
            else (None, ())
        )
        _validate_no_conflicts(
            func, request_param_name, body, query, path, headers, request_model, query_param_names
        )

        # Pre-build TypeAdapter for response_model at decoration time (#97).
        # Construction is itself Pydantic-specific and must not be unconditional:
        # a custom ValidationAdapter backend may be configured with a
        # response_model it validates and serializes on its own terms (e.g. a
        # plain class with no pydantic-core schema at all), which would
        # otherwise fail construction here before that backend ever runs
        # (#539). A failure here only means "no pre-built hint is available";
        # it is never a decoration-time error on its own -- the configured
        # adapter's own validate_response()/serialize_response() decide
        # whether the response_model it was actually given is usable.
        response_type_adapter: TypeAdapter[Any] | None = None
        if response_model is not None:
            try:
                response_type_adapter = TypeAdapter(response_model)
            except Exception:
                response_type_adapter = None

        config = PipelineConfig(
            body=body,
            query=query,
            query_params_model=query_params_model,
            query_param_names=query_param_names,
            path=path,
            headers=headers,
            request_model=request_model,
            response_model=response_model,
            adapter=adapter,
            error_formatter=error_formatter,
            validation_error_response=validation_error_response,
            error_type_adapter=error_type_adapter,
            expose_internal_errors=expose_internal_errors,
            func_params=func_params,
            request_param_name=request_param_name,
            response_type_adapter=response_type_adapter,
            response_by_alias=response_by_alias,
            response_exclude_none=response_exclude_none,
            response_exclude_unset=response_exclude_unset,
            success_status_code=status_code,
            handler_name=getattr(func, "__qualname__", None) or getattr(func, "__name__", None),
            max_body_bytes=max_body_bytes,
            require_json_content_type=require_json_content_type,
            aggregate_validation_errors=aggregate_validation_errors,
        )

        wrapper = _make_wrapper(func, config, is_async=is_async)
        return wrapper

    return decorator


# ---------------------------------------------------------------------------
# Decorator-time helpers (configuration validation, not request processing)
# ---------------------------------------------------------------------------


def _check_validation_error_response(
    validation_error_response: ValidationErrorResponse | None,
    error_formatter: ErrorFormatter | None,
) -> tuple[ValidationErrorResponse | None, TypeAdapter[Any] | None]:
    """Normalize the fixed validation-error declaration.

    Returns the canonicalized declaration and the optional error-model adapter.
    """
    error_type_adapter: TypeAdapter[Any] | None = None
    if validation_error_response is not None:
        if not isinstance(validation_error_response, ValidationErrorResponse):
            raise TypeError("validation_error_response must be ValidationErrorResponse or None")
        fixed_status = validation_status(validation_error_response.status_code)
        fixed_media = json_media_type(validation_error_response.media_type)
        error_model = validation_error_response.response_model
        if error_formatter is None and (
            fixed_media != "application/json" or error_model is not None
        ):
            raise ValueError("custom error media type or response_model requires error_formatter")
        if error_model is not None:
            error_type_adapter = TypeAdapter(error_model)
        validation_error_response = ValidationErrorResponse(
            status_code=fixed_status, media_type=fixed_media, response_model=error_model
        )
    return validation_error_response, error_type_adapter


def _check_request_options(
    *,
    expose_internal_errors: bool,
    query: Any,
    query_params: Mapping[str, Any] | None,
    adapter: ValidationAdapter | None,
    max_body_bytes: int | None,
    require_json_content_type: bool,
    aggregate_validation_errors: bool,
    response_model: Any,
    response_serialization: tuple[bool, bool, bool],
) -> dict[str, Any]:
    """Check scalar and conflicting decorator options; return ``query_params`` declarations.

    ``response_serialization`` is ``(response_by_alias, response_exclude_none,
    response_exclude_unset)``. The check order is part of the error contract.
    """
    response_by_alias, response_exclude_none, response_exclude_unset = response_serialization
    if not isinstance(expose_internal_errors, bool):
        raise TypeError("expose_internal_errors must be a bool")
    if query_params is not None and not isinstance(query_params, Mapping):
        raise TypeError("query_params must be a mapping or None")
    declarations = dict(query_params or {})
    if declarations and query is not None:
        raise ValueError("query and nonempty query_params are mutually exclusive")
    if declarations and adapter is not None and type(adapter) is not PydanticAdapter:
        raise TypeError("query_params requires an exact PydanticAdapter instance")
    if max_body_bytes is not None and (
        isinstance(max_body_bytes, bool)
        or not isinstance(max_body_bytes, int)
        or max_body_bytes <= 0
    ):
        raise ValueError("max_body_bytes must be a positive integer")
    if not isinstance(require_json_content_type, bool):
        raise TypeError("require_json_content_type must be a bool")
    if not isinstance(aggregate_validation_errors, bool):
        raise TypeError("aggregate_validation_errors must be a bool")

    if response_model is None and (
        not response_by_alias or response_exclude_none or response_exclude_unset
    ):
        raise ValueError("response serialization options require response_model")
    return declarations


def _reject_pydantic_v1_models(options: tuple[tuple[str, Any], ...]) -> None:
    """Raise ``TypeError`` if any ``(option_name, model)`` is a Pydantic v1 model class."""
    for option_name, model in options:
        legacy_module = sys.modules.get("pydantic.v1")
        legacy_base = getattr(legacy_module, "BaseModel", None)
        if legacy_base is not None and isinstance(model, type) and issubclass(model, legacy_base):
            raise TypeError(
                f"{option_name} uses a Pydantic v1 model; Pydantic v2 models are required"
            )


def _is_function_builder(func: Any) -> bool:
    """Return ``True`` if *func* is an Azure Functions ``FunctionBuilder``.

    A ``FunctionBuilder`` reaches this decorator only when ``@validate_http`` was
    applied *above* ``@app.route`` (wrong order), in which case the real handler
    is never wrapped and validation is silently disabled.  We detect it via a
    real ``isinstance`` check against the SDK type, falling back to a type-name
    match only when the SDK class cannot be imported.
    """
    if _FunctionBuilder is not None and isinstance(func, _FunctionBuilder):
        return True
    return type(func).__name__ == "FunctionBuilder"


#: Namespace key written by ``azure-functions-logging``'s ``@with_context``.
#: Matched as a literal string (no import of that package) per the shared
#: ``_azure_functions_metadata`` contract. See azure-functions-logging#310.
_LOGGING_NAMESPACE = "logging"


def _has_logging_metadata(func: Any) -> bool:
    """Return ``True`` if *func* already carries logging (``@with_context``) metadata.

    This happens only when ``@with_context`` was applied *before* (inner to)
    ``@validate_http`` — i.e. ``@validate_http`` is above ``@with_context``, the
    wrong order. Detection reads the shared ``_azure_functions_metadata`` dict for
    the ``"logging"`` namespace using the literal key, without importing the
    logging package.
    """
    metadata = getattr(func, METADATA_ATTR, None)
    return isinstance(metadata, dict) and _LOGGING_NAMESPACE in metadata


def _find_request_param(
    func: Callable[..., Any],
    func_params: Mapping[str, inspect.Parameter],
) -> str:
    """Find the first positional parameter name (the HttpRequest slot).

    Raises:
        ValueError: If no positional parameter exists.
    """
    request_param_name = next(
        (
            param_name
            for param_name, param in func_params.items()
            if param.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ),
        None,
    )

    if request_param_name is None:
        func_name = getattr(func, "__name__", repr(func))
        raise ValueError(
            f"Function {func_name} must accept an HttpRequest parameter "
            f"as its first positional argument"
        )

    return request_param_name


def _validate_no_conflicts(
    func: Callable[..., Any],
    request_param_name: str,
    body: Any,
    query: Any,
    path: Any,
    headers: Any,
    request_model: Any,
    query_param_names: tuple[str, ...] = (),
) -> None:
    """Raise ``ValueError`` if the first positional parameter name collides
    with an injected parameter name.
    """
    _injected: dict[str, Any] = {
        "body": body,
        "query": query,
        "path": path,
        "headers": headers,
        "req_model": request_model,
    }
    if request_param_name in _injected and _injected[request_param_name] is not None:
        func_name = getattr(func, "__name__", repr(func))
        raise ValueError(
            f"Function {func_name}: first positional parameter '{request_param_name}' "
            f"conflicts with a @validate_http injected parameter of the same name. "
            f"Rename it (e.g. to 'req' or 'http_request')."
        )
    parameters = inspect.signature(func).parameters
    try:
        annotations = get_type_hints(func)
    except (NameError, TypeError):
        annotations = getattr(func, "__annotations__", {})
    for name, parameter in parameters.items():
        if name == request_param_name or name in _injected or name in query_param_names:
            continue
        if parameter.default is not inspect.Parameter.empty:
            continue
        annotation = annotations.get(name)
        expected = [
            key for key, model in _injected.items() if model is not None and annotation is model
        ]
        if expected:
            raise ValueError(
                f"Function {func.__name__}: parameter '{name}' matches a configured model; "
                f"expected injected parameter name(s): {', '.join(expected)}. "
                "Validation injects by name, not by type."
            )


_MISSING: Any = object()  # sentinel for absent req argument


def _validation_injected_names(config: Any) -> set[str]:
    """Return the handler param names that the validation pipeline fills.

    These are the ``@validate_http``-injected inputs (``body``/``query``/``path``/
    ``headers``/``req_model``/``http_request``). They must be HIDDEN from the
    worker-visible signature because they have no Azure Functions binding -- the
    values are derived from the HTTP request, not bound by the worker. Mirrors
    the injection logic in :mod:`.pipeline` (``_inject_body`` / ``_inject_named``).
    """
    fp = config.func_params
    names: set[str] = set(getattr(config, "query_param_names", ()))
    if config.body is not None:
        if "body" in fp:
            names.add("body")
        elif "req_model" in fp and config.request_model is not None:
            names.add("req_model")
    if config.query is not None and "query" in fp:
        names.add("query")
    if config.path is not None and "path" in fp:
        names.add("path")
    if config.headers is not None and "headers" in fp:
        names.add("headers")
    if "http_request" in fp and config.request_param_name != "http_request":
        names.add("http_request")
    return names


def _passthrough_params(config: Any) -> list[tuple[str, inspect.Parameter]]:
    """Return handler params the worker must still see and bind (issue #297).

    Passthrough params are the extra input/output binding params a handler may
    declare alongside the request param -- e.g. ``@app.durable_client_input``
    (``client``) or ``@app.cosmos_db_output`` (``order_doc``). The worker
    indexer matches these to their registered bindings BY NAME, so they must
    appear in the exposed signature. Excluded are: the HTTP request param
    itself (exposed under its own name -- ``config.request_param_name`` --
    not a hardcoded ``req``, so a custom ``trigger_arg_name`` is preserved;
    see #538), the validation-injected params, and any ``*args``/``**kwargs``
    catch-alls. Worker-injected ``context`` remains visible so the worker
    knows to supply it.
    """
    hidden = _validation_injected_names(config) | {config.request_param_name}
    variadic = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
    return [
        (name, param)
        for name, param in config.func_params.items()
        if name not in hidden and param.kind not in variadic
    ]


class WorkerCompat:
    """Make a validation wrapper look like the original handler to the worker.

    The Azure Functions worker (``index_function_app`` / ``loader.py``) inspects
    the registered callable to locate the HTTP trigger parameter and to build
    its annotation map.  Our wrapper uses a ``req`` positional plus a ``**_kw``
    catch-all, which -- if exposed verbatim -- makes the worker either skip the
    handler or raise ``FunctionLoadError``.  This strategy object applies the
    compatibility shims that hide those internals while still exposing the
    passthrough binding params the worker must bind (issue #297).
    """

    # See ._metadata_helpers.copy_identity_attrs for the rationale (no
    # __wrapped__, no __dict__ aliasing).  The attribute set is the canonical
    # SAFE_IDENTITY_ATTRS shared across the DX toolkit.

    def apply(
        self,
        wrapper: Callable[..., Any],
        func: Callable[..., Any],
        config: Any,
    ) -> None:
        """Apply all worker-compatibility shims to *wrapper* in place."""
        self._copy_safe_metadata(wrapper, func)
        passthrough = _passthrough_params(config)
        annotations = self._resolve_passthrough_annotations(func, passthrough)
        request_param_name = config.request_param_name or "req"
        self._override_signature(wrapper, request_param_name, passthrough, annotations)
        self._set_annotations(wrapper, annotations)

    def _copy_safe_metadata(self, wrapper: Callable[..., Any], func: Callable[..., Any]) -> None:
        """Copy safe identity attributes without setting ``__wrapped__``.

        Delegates to the canonical :func:`copy_identity_attrs` helper.
        ``functools.update_wrapper`` is intentionally not used because it sets
        ``__wrapped__ = func``; some worker builds follow it back to the
        original function, see ``co_argcount > 1``, and fail to register.
        """
        copy_identity_attrs(wrapper, func, SAFE_IDENTITY_ATTRS)

    def _resolve_passthrough_annotations(
        self,
        func: Callable[..., Any],
        passthrough: list[tuple[str, inspect.Parameter]],
    ) -> dict[str, Any]:
        """Resolve passthrough param annotations to real type objects.

        Handlers commonly use ``from __future__ import annotations`` (PEP 563),
        so ``inspect.signature`` yields annotations as *strings*. The worker
        resolves binding types via ``get_type_hints`` against the *handler's*
        globals; our wrapper lives in this module with different globals, so a
        raw string like ``"func.Out[str]"`` would fail to resolve. We therefore
        resolve against ``func`` at decoration time and store the concrete type
        objects, which need no further evaluation.
        """
        if not passthrough:
            return {}
        # Fast path: resolve every annotation in one pass.
        try:
            hints = get_type_hints(func)
        except Exception:  # pragma: no cover - defensive; user-module resolution
            hints = None
        if hints is not None:
            return {name: hints[name] for name, _param in passthrough if name in hints}
        # Fallback: a single unresolvable annotation must not drop *all* binding
        # annotations (all-or-nothing get_type_hints failure). Resolve each
        # passthrough param independently so the surviving bindings stay typed.
        func_globals = getattr(func, "__globals__", {})
        resolved: dict[str, Any] = {}
        for name, param in passthrough:
            annotation = self._resolve_one_annotation(param.annotation, func_globals)
            if annotation is not inspect.Parameter.empty:
                resolved[name] = annotation
        return resolved

    @staticmethod
    def _resolve_one_annotation(annotation: Any, func_globals: Mapping[str, Any]) -> Any:
        """Resolve a single (possibly stringized) annotation in isolation.

        Returns ``inspect.Parameter.empty`` when the annotation is absent or
        cannot be resolved, so one bad annotation never poisons the others.
        Resolution reuses ``get_type_hints`` on a throwaway probe carrying only
        this annotation (no ``eval``), evaluated against the handler's globals.
        """
        if annotation is inspect.Parameter.empty:
            return inspect.Parameter.empty
        if not isinstance(annotation, str):
            return annotation
        probe = types.FunctionType((lambda: None).__code__, dict(func_globals))
        probe.__annotations__ = {"a": annotation}
        try:
            return get_type_hints(probe).get("a", inspect.Parameter.empty)
        except Exception:  # pragma: no cover - user annotation resolution
            return inspect.Parameter.empty

    def _override_signature(
        self,
        wrapper: Callable[..., Any],
        request_param_name: str,
        passthrough: list[tuple[str, inspect.Parameter]],
        annotations: Mapping[str, Any],
    ) -> None:
        """Expose the request param plus any passthrough binding params, hiding ``**_kw``.

        Prevents ``FunctionLoadError: 'the following parameters are declared in
        Python but not in the function definition: {'_kw'}'`` at load time, while
        still surfacing extra-binding params (``client``, ``order_doc``, ...) so
        the worker can bind them by name (issue #297).

        The exposed name MUST match the handler's actual request parameter name
        (``config.request_param_name``, e.g. ``"request"`` for
        ``@app.route(trigger_arg_name="request")``), not a hardcoded ``"req"``:
        the worker's ``validate_function_params()`` rejects a callable whose
        Python signature names disagree with its SDK binding names, so a custom
        ``trigger_arg_name`` handler would fail to index entirely (#538). The
        wrapper's own real parameter is still literally named ``req`` in its
        closure (see ``_make_wrapper``), which is irrelevant here: Python
        resolves a call by the callee's actual parameter names regardless of
        ``__signature__``, and ``_make_wrapper``'s own ``_kw.pop(orig_name, req)``
        already recovers the value correctly whichever name the worker used.
        """
        params = [inspect.Parameter(request_param_name, inspect.Parameter.POSITIONAL_OR_KEYWORD)]
        for name, param in passthrough:
            params.append(
                inspect.Parameter(
                    name,
                    inspect.Parameter.POSITIONAL_OR_KEYWORD,
                    default=param.default,
                    annotation=annotations.get(name, inspect.Parameter.empty),
                )
            )
        setattr(wrapper, "__signature__", inspect.Signature(params))

    def _set_annotations(
        self,
        wrapper: Callable[..., Any],
        annotations: Mapping[str, Any],
    ) -> None:
        """Set ``__annotations__`` to only the passthrough binding types.

        The request parameter is intentionally left unannotated: with an
        explicit ``typing.Any`` annotation the worker raises ``binding <name>
        has invalid non-type annotation``; with no annotation it falls back to
        ``HttpRequest`` type inference. Passthrough binding params keep their
        (resolved) annotations so the worker can validate output bindings such
        as ``func.Out[...]``.
        """
        wrapper.__annotations__ = dict(annotations)


_WORKER_COMPAT = WorkerCompat()


def _make_wrapper(
    func: Callable[..., Any],
    config: Any,
    *,
    is_async: bool,
) -> Callable[..., Any]:
    """Return a wrapper whose visible signature satisfies the Azure Functions worker.

    The worker (``index_function_app`` / ``loader.py``) inspects ``co_argcount``
    and ``co_varnames`` on the registered callable to locate the HTTP trigger
    parameter.  A ``*args``/``**kwargs``-only wrapper has ``co_argcount == 0``
    and is silently skipped — producing an empty function list on the deployed app.

    We declare a real ``req`` positional parameter (``co_argcount == 1``) so the
    worker recognises the handler.  Callers may also pass the request via its
    *original* parameter name as a keyword argument (e.g. ``handler(request=r)``).
    In that case ``req`` receives a sentinel value and we look up the real object
    from ``**_kw`` using ``config.request_param_name``.

    ``functools.update_wrapper`` is intentionally **not** used because it sets
    ``__wrapped__ = func``, and some Azure Functions worker builds follow
    ``__wrapped__`` to the original function — seeing ``co_argcount > 1`` and
    failing to register the handler.  We copy only the safe metadata attributes.
    """
    orig_name: str = config.request_param_name or "req"

    if is_async:

        async def _async_wrapper(  # noqa: ANN202
            req: Any = _MISSING, **_kw: Any
        ) -> Any:  # noqa: ANN401
            _req = _kw.pop(orig_name, req) if req is _MISSING else req
            return await run_pipeline_async(func, (_req,), _kw, config)

        wrapper: Callable[..., Any] = _async_wrapper
    else:

        def _sync_wrapper(  # noqa: ANN202
            req: Any = _MISSING, **_kw: Any
        ) -> Any:  # noqa: ANN401
            _req = _kw.pop(orig_name, req) if req is _MISSING else req
            return run_pipeline(func, (_req,), _kw, config)

        wrapper = _sync_wrapper

    _WORKER_COMPAT.apply(wrapper, func, config)

    # Expose validation metadata for external tool integration (e.g., OpenAPI bridge).
    # Uses the ecosystem-wide convention attribute so consumers never need to import
    # this package.  The "validation" namespace is reserved for this package.
    _payload: ValidationMetadata = {
        "version": 1,
        "body": config.body,
        "query": config.query,
        "path": config.path,
        "headers": config.headers,
        "response_model": config.response_model,
    }
    set_validation_metadata(wrapper, func, _payload)

    # Also expose the shared, OpenAPI-ready "endpoint" namespace (self-contained
    # JSON Schema) that openapi consumes without importing this package. Both
    # namespaces are written this cycle for backward compatibility.
    set_endpoint_metadata(wrapper, wrapper, build_endpoint_metadata(config))

    return wrapper
