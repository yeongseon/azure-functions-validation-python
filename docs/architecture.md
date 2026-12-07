# Architecture

`azure-functions-validation` is intentionally small, explicit, and composable.
The package centers on one public abstraction: a decorator that enforces request
and response contracts around Azure Functions HTTP handlers.

## Design Objectives

- Keep public API minimal.
- Keep runtime validation deterministic.
- Separate framework integration from validation mechanics.
- Favor typed contracts over ad-hoc request parsing.
- Avoid global mutable configuration.

!!! tip "Mental model"
    The decorator builds a pipeline once at import time and executes that
    pipeline for each request.

## High-level flow

```mermaid
flowchart TD
    X[Request extraction] --> V[Model validation]
    V --> H[Invoke or await handler]
    H --> C[Response handling]
    C --> O[HTTP response]
    V -->|Failure| F[Format error]
    F --> O
```

This is the actual orchestration in
[`pipeline.py`](https://github.com/yeongseon/azure-functions-validation-python/blob/main/src/azure_functions_validation/pipeline.py):

1. `_prepare_invocation` resolves the request, then `_parse_inputs` delegates
   extraction and model validation to the configured adapter in **body, query,
   path, headers** order. Only configured sources run. Body policies run before
   body parsing. Inputs are validated even if the handler does not declare an
   injection parameter; matching names receive typed values.
2. `run_pipeline` invokes a sync handler; `run_pipeline_async` awaits an async
   handler. Both use the same input and response helpers. Validation failure
   returns early, without running business logic.
3. `_build_response` returns raw SDK `HttpResponse` objects unchanged. Otherwise
   it handles a response envelope if present, validates against `response_model`
   **when configured**, checks the final value for `None`, and then serializes.
   Without a model, response validation is skipped and `adapter.serialize` runs;
   with one, `adapter.serialize_response` uses the declared contract. Model
   validation returns a validated value, **not** encoded bytes/media.
4. The pipeline constructs an SDK response using the configured success status
   (default 200). Final accepted `None` produces empty 204, not JSON `null`.
   See the existing [response handling rules](usage.md#response-validation-patterns)
   for envelope restrictions and bypass behavior.

### Failure branch

- Request model failures default to **422**; malformed syntax is **400**.
  Opt-in byte and media-type policies add **413** and **415**. Cross-source
  aggregation collects model failures, not malformed JSON or internal faults.
- Request binding failures and adapter/response validation or serialization
  faults are formatted as sanitized **500** responses.
- A handler's explicit `HttpError` goes through the formatter with its declared
  status. **Other business-handler exceptions propagate to the host/caller**;
  this decorator is not a catch-all application exception middleware.
- `format_error_response` owns error shaping and formatter precedence. A fixed
  request-validation error contract can override eligible schema-error transport;
  it does not change all errors sharing a numeric status.

The flow was checked against `_prepare_invocation`, `_parse_inputs`,
`run_pipeline`, `run_pipeline_async` and `_build_response` at source ref
`6d433df` (Validation 0.18.0). Routing, auth and the Azure host are outside this
pipeline; OpenAPI generation is not a request-processing step.

## Module responsibilities

### `decorator.py` (public entry point)

Owns:

- `validate_http(...)` API
- import-time configuration checks
- sync/async wrapper selection
- creation of immutable pipeline configuration

Not responsible for:

- actual per-request parsing and serialization logic

### `pipeline.py` (internal execution engine)

Owns:

- `PipelineConfig` data structure
- request object resolution
- input parsing orchestration
- response validation and serialization orchestration

Primary internal entry points:

- `run_pipeline(...)`
- `run_pipeline_async(...)`

### `adapter.py` (validation backend abstraction)

Owns:

- adapter protocol shape (`ValidationAdapter`)
- default implementation (`PydanticAdapter`)
- source parsing semantics (body/query/path/headers)
- serialization and default error formatting

!!! note "Extensibility"
    The adapter abstraction exists for advanced usage. Most deployments should
    keep the default `PydanticAdapter`.

### `errors.py` (error types and formatting)

Owns:

- `MalformedRequestError` for explicit malformed-client-input classification
- `ResponseValidationError`
- `ErrorFormatter` alias
- `format_error_response(...)`

Error shaping policy:

- validation/parsing errors use structured JSON payloads
- `MalformedRequestError` maps to 400, `AdapterValidationError` maps to 422,
  and all other adapter exceptions map to a logged, sanitized 500
- request binding failures are internal pipeline errors and map to a logged,
  sanitized 500
- custom formatters receive original exceptions for 4xx errors
- 500-level originals are logged once with traceback, while custom formatters
  receive a sanitized `InternalServerError` by default
- `expose_internal_errors=True` is an unsafe compatibility opt-in


## Module boundaries

```mermaid
flowchart LR
    DEC["decorator.py\n@validate_http"]
    PL["pipeline.py\nrun_pipeline()"]
    AD["adapter.py\nPydanticAdapter"]
    ERR["errors.py\nResponseValidationError"]

    DEC -- "creates PipelineConfig" --> PL
    PL -- "delegates parsing\n+ serialization" --> AD
    PL -- "on error" --> ERR
    AD -- "raises" --> ERR
```


### What this package owns

| Concern | Description |
| --- | --- |
| Request extraction | Parse body/query/path/headers from `HttpRequest` |
| Runtime validation | Enforce Pydantic contracts before handler execution |
| Response enforcement | Validate outbound payloads against `response_model` |
| Error envelope policy | Emit consistent `{"detail": [...]}` validation payloads |
| Decorator semantics | Injection names and conflict rules |

### What this package does not own

- Azure Functions route registration mechanics
- Authentication and authorization
- Business/domain logic
- Data persistence
- OpenAPI specification generation or documentation rendering (owned by [`azure-functions-openapi`](https://github.com/yeongseon/azure-functions-openapi); use `register_openapi_metadata()` to register a similar core metadata shape programmatically)
- LangGraph runtime exposure or graph deployment (owned by [`azure-functions-langgraph`](https://github.com/yeongseon/azure-functions-langgraph))

## Public API Boundary

Selected exported symbols (see [API Reference](api.md) for the complete surface):

- `validate_http` — decorator for HTTP request/response validation
- `ResponseValidationError` — exception type for response model validation failures
- `SerializationError` — exception type for response serialization failures
- `ErrorFormatter` — type alias for custom error formatting callables
- `HttpError` — raise from a handler to return a controlled error envelope
- `InternalServerError` — sanitized exception passed to custom 5xx formatters
- `MalformedRequestError` — custom adapters raise this for malformed client syntax
- `ValidationAdapter` — the adapter protocol (public extension point)
- `PydanticAdapter` — the default Pydantic v2 adapter implementation
- `AdapterValidationError` — normalized backend-independent validation failure
- `AdapterConformanceTests` — reusable public adapter contract tests
- `__version__` — package version string

Everything else (`PipelineConfig`, internal pipeline functions) is not part of
the top-level public API.

## Key Design Decisions

### 1. Pydantic v2 adapter pattern

Validation is delegated to a `ValidationAdapter` protocol. The default `PydanticAdapter` uses Pydantic v2 for validation and type coercion. The protocol exists for extensibility but most deployments should use the default.

The protocol's parser exception taxonomy is part of that public contract:
`MalformedRequestError` means malformed client syntax (`400`),
`AdapterValidationError` means model validation failure (`422`), and every other
exception—including `ValueError`—means an adapter fault (`500`).

### 2. Immutable pipeline configuration

`PipelineConfig` captures all decorator parameters at decoration time and is frozen for the lifetime of the handler. Per-request validation reuses the same config without mutation.

### 3. Keyword-only decorator parameters

`validate_http(...)` accepts only keyword arguments. This prevents positional-argument mistakes and makes call sites self-documenting.

### 4. Sync/async wrapper selection

The decorator inspects the handler at decoration time and selects either `_sync_wrapper` or `_async_wrapper`. No runtime branching per request.

### 5. Import-time configuration validation

Invalid decorator configuration (e.g. conflicting parameters) raises exceptions at decoration time (typically module import). This fails fast rather than surfacing errors only at request time.

## Invariants and guarantees

- `validate_http` parameters are keyword-only.
- first positional handler parameter must be request-like.
- `request_model` cannot be combined with other request source parameters.
- response model validation runs unless handler returns `HttpResponse` directly.
- custom formatter is handler-scoped.

!!! warning "Import-time failures"
    Invalid decorator configuration raises exceptions when modules are imported,
    not only at request time.

## Anti-patterns to avoid

| Anti-pattern | Why it causes problems |
| --- | --- |
| Reimplementing request parsing inside handlers | Duplicates validation logic and increases drift |
| Skipping `response_model` on public APIs | Allows accidental contract breakage |
| Coupling this package to external API documentation types | Reduces modularity and maintainability |
| Overusing custom formatters everywhere | Fragments client error handling contracts |

## Related Documents

- [Usage](usage.md)
- [Configuration](configuration.md)
- [API Reference](api.md)
- [Troubleshooting](troubleshooting.md)

## Sources

- [Azure Functions Python developer reference](https://learn.microsoft.com/en-us/azure/azure-functions/functions-reference-python)
- [Azure Functions HTTP trigger](https://learn.microsoft.com/en-us/azure/azure-functions/functions-bindings-http-webhook-trigger)
- [Supported languages in Azure Functions](https://learn.microsoft.com/en-us/azure/azure-functions/supported-languages)

## See Also

- [azure-functions-langgraph — Architecture](https://github.com/yeongseon/azure-functions-langgraph) — LangGraph deployment adapter
- [azure-functions-openapi — Architecture](https://github.com/yeongseon/azure-functions-openapi) — OpenAPI spec generation and Swagger UI
- [azure-functions-logging — Architecture](https://github.com/yeongseon/azure-functions-logging) — Structured logging with contextvars
- [azure-functions-doctor — Architecture](https://github.com/yeongseon/azure-functions-doctor) — Pre-deploy diagnostic CLI
- [azure-functions-scaffold — Architecture](https://github.com/yeongseon/azure-functions-scaffold) — Project scaffolding CLI
