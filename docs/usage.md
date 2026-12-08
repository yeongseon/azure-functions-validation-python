# Usage

Start with [Quickstart](getting-started.md), then choose the boundary you need:

- [Request body](#body-only), [query](#query-only), [path](#path-only),
  [headers](#headers-only)
- [Response validation and serialization](#response-validation-patterns)
- [Custom errors](#error-handling-strategies), [custom adapters](#custom-adapters)
- [Sync and async handlers](#sync-and-async-handlers)
- [Pydantic behavior](pydantic-behavior.md) and [OpenAPI integration](openapi-integration.md)

## Choosing an error strategy

Keep the default formatter for stable 422 JSON envelopes. Use a dictionary
`ErrorFormatter` to customize bodies without transport changes. Declare
`validation_error_response=ValidationErrorResponse(status_code=400,
media_type="application/problem+json", response_model=Problem)` for a fixed
request-schema contract, or return `ErrorResponseSpec` for dynamic eligible
errors. The formatter always receives the original status. Fixed contracts
publish metadata v2; dynamic formatter variants require explicit application
documentation. See [configuration](configuration.md#validation_error_response)
and the [RFC 9457 example](examples/custom_error_handler.md).

This guide covers production patterns for `@validate_http` in the Azure Functions
Python v2 programming model.

If you are new to the package, start with [Quickstart](getting-started.md) and
then return here for deeper patterns.

## Baseline Pattern

```python
import azure.functions as func
from pydantic import BaseModel, Field

from azure_functions_validation import validate_http


class CreateUserBody(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str


class CreateUserResult(BaseModel):
    user_id: int
    message: str


app = func.FunctionApp()


@app.function_name(name="create_user")
@app.route(route="users", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
@validate_http(body=CreateUserBody, response_model=CreateUserResult)
def create_user(req: func.HttpRequest, body: CreateUserBody) -> CreateUserResult:
    return CreateUserResult(user_id=1, message=f"Created {body.name}")
```

!!! tip "Mental model"
    Think of the decorator as a request/response contract layer:
    parse -> validate -> call handler -> validate response -> serialize.

## Strict API boundary models

The decorator respects each model's Pydantic configuration. A plain
`BaseModel` uses lax coercion and ignores unknown fields: for example, `"123"`
can become an integer and an undeclared field is dropped. For closed JSON body
contracts, derive request models from a reusable base:

```python
from pydantic import BaseModel, ConfigDict


class StrictApiModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
```

Do not automatically reuse that strict base for `query=`, `path=`, or
`headers=` models. Those values arrive as strings, so `strict=True` rejects
common inputs such as `?limit=10` for an `int` field. Use a separate model with
`ConfigDict(extra="forbid")` when you want normal URL/header parsing while
still rejecting unknown fields.

See [Strict API boundary models](strict-models.md) for runnable permissive and
strict examples, exact `422` bodies, and source-specific recommendations.

## Input source patterns

### Body only

Use `body=Model` when your endpoint is driven only by JSON payload data.
For required/nullable fields, inbound aliases, strictness, nested inputs and
empty bodies, see [Pydantic behavior](pydantic-behavior.md).

```python
@validate_http(body=CreateUserBody)
def handler(req: func.HttpRequest, body: CreateUserBody) -> dict[str, str]:
    return {"name": body.name}
```

For an endpoint that requires JSON and caps the application-visible body at 1
MiB, opt in explicitly:

```python
@validate_http(
    body=CreateUserBody,
    max_body_bytes=1_048_576,
    require_json_content_type=True,
)
def protected_handler(req: func.HttpRequest, body: CreateUserBody) -> dict[str, str]:
    return {"name": body.name}
```

This returns `413` above the byte limit and `415` for a non-empty body without
a JSON media type. Azure has already buffered the request, so enforce transport
limits in the host or API Management too.

### Query only

```python
class ListQuery(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


@validate_http(query=ListQuery)
def list_items(req: func.HttpRequest, query: ListQuery) -> dict[str, int]:
    return {"limit": query.limit, "offset": query.offset}
```

### Scalar query inputs without a model

```python
from typing import Annotated


@validate_http(query_params={"page": Annotated[int, Field(ge=1)], "tags": list[str]})
def search(req: func.HttpRequest, *, tags: list[str], page: int = 1) -> dict[str, object]:
    return {"page": page, "tags": tags}
```

`?tags=a&tags=b` injects `["a", "b"]`; omitted `page` injects validated `1`.
Only explicit keyword-only declarations are injected; no handler annotation is
inferred. Do not combine a nonempty declaration with `query=Model`. The same
pattern works with async handlers, body/path/header models, and aggregation.
See [the full scalar-query contract](configuration.md#query_params) for aliases,
defaults and worker-binding limits.

### Path only

```python
class UserPath(BaseModel):
    user_id: int = Field(ge=1)


@validate_http(path=UserPath)
def get_user(req: func.HttpRequest, path: UserPath) -> dict[str, int]:
    return {"user_id": path.user_id}
```

### Headers only

```python
from pydantic import ConfigDict


class RequestHeaders(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    x_request_id: str = Field(alias="x-request-id")


@validate_http(headers=RequestHeaders)
def inspect_headers(req: func.HttpRequest, headers: RequestHeaders) -> dict[str, str]:
    return {"request_id": headers.x_request_id}
```

!!! note "Header aliases"
    Header keys usually contain hyphens. Use `Field(alias="x-header-name")`
    plus `ConfigDict(populate_by_name=True)` when your Python attribute uses
    underscores.

## Combining body + query + headers

This is a common production shape for list/search endpoints.

```python
import azure.functions as func
from pydantic import BaseModel, ConfigDict, Field

from azure_functions_validation import validate_http


class SearchBody(BaseModel):
    terms: list[str]


class SearchQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class SearchHeaders(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    x_request_id: str = Field(alias="x-request-id")


class SearchResponse(BaseModel):
    request_id: str
    page: int
    page_size: int
    count: int
    items: list[str]


app = func.FunctionApp()


@app.function_name(name="search")
@app.route(route="search", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
@validate_http(
    body=SearchBody,
    query=SearchQuery,
    headers=SearchHeaders,
    response_model=SearchResponse,
)
def search(
    req: func.HttpRequest,
    body: SearchBody,
    query: SearchQuery,
    headers: SearchHeaders,
) -> SearchResponse:
    items = [term.upper() for term in body.terms]
    return SearchResponse(
        request_id=headers.x_request_id,
        page=query.page,
        page_size=query.page_size,
        count=len(items),
        items=items,
    )
```

!!! example "When to combine"
    Use combined validation when each source has distinct semantics:
    body for domain payload, query for paging/filtering, headers for metadata.

## `request_model` shorthand (deprecated)

!!! warning "Deprecated — use `body`"
    `request_model` is a deprecated alias for `body` and emits a
    `DeprecationWarning`. Prefer `body=` (which injects a parameter named
    `body`). `request_model` will be removed in a future release.

`request_model` is shorthand for body validation and injects `req_model`.

```python
class CreateTaskBody(BaseModel):
    title: str


# Preferred:
@validate_http(body=CreateTaskBody)
def create_task(req: func.HttpRequest, body: CreateTaskBody) -> dict[str, str]:
    return {"title": body.title}
```

!!! warning "Non-combinable shorthand"
    Do not combine `request_model` with `body`, `query`, `path`, or `headers`.
    The decorator rejects this configuration at import time.

## Response validation patterns

### Per-return status and headers without bypassing validation

```python
from azure_functions_validation import ResponseSpec


@validate_http(response_model=ItemOut, status_code=202)
def create_item(req: func.HttpRequest) -> ResponseSpec[ItemOut]:
    return ResponseSpec(
        content=ItemOut(id=1, name="alpha"),
        status_code=201,
        headers={"Location": "/api/items/1"},
    )
```

`ResponseSpec` unwraps once and follows normal model validation, declared-model
field filtering and serialization options. Omitted status inherits `status_code=`;
without a model the configured adapter serializes content once. The envelope has
**no `media_type`**: the serializer owns the representation. Use ordered pairs for
repeated `Set-Cookie` fields, never a comma-joined value. Headers follow the
[shared safety policy](configuration.md#validation_error_response).

!!! warning "None overrides even an explicit status"
    Unmodelled or successfully validated `None` produces empty **204**, even with
    `status_code=201` or `202`, preserving valid custom headers. A nonnullable model
    still rejects `None`. Statuses **204/205/304 require final content `None`**;
    non-None data produces formatted 500, never silent data loss. Use raw
    `func.HttpResponse` for intentional empty 201/202, or empty 205/304.
    Caller `Content-Type` is invalid without content; otherwise it must agree
    with the serializer. Invalid status/header fields and nested response objects
    produce formatted 500. Status must be integer 200–599, not bool (`HTTPStatus`
    members are accepted), including an inherited status on this opt-in path.

A runnable, offline-tested version of this pattern is in the
[Response Overrides example](examples/response_overrides.md).

Endpoint metadata remains a **non-exhaustive fallback description**, not a list
of every runtime-selected status/header. Document additional outcomes explicitly
in the application; return annotations do not create metadata declarations.

### Pattern A: model instance return

```python
class PingResponse(BaseModel):
    status: str


@validate_http(response_model=PingResponse)
def ping(req: func.HttpRequest) -> PingResponse:
    return PingResponse(status="ok")
```

### Pattern B: dict return validated against model

```python
class HealthResponse(BaseModel):
    name: str
    status: str


@validate_http(response_model=HealthResponse)
def health(req: func.HttpRequest) -> dict[str, str]:
    return {"name": "api", "status": "ready"}
```

### Pattern C: list response model

```python
class ItemOut(BaseModel):
    id: int
    name: str


@validate_http(response_model=list[ItemOut])
def list_items(req: func.HttpRequest) -> list[dict[str, object]]:
    return [{"id": 1, "name": "alpha"}, {"id": 2, "name": "beta"}]
```

### Pattern D: bypass with `HttpResponse`

```python
@validate_http(response_model=HealthResponse)
def custom_status(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse(status_code=204)
```

!!! note "Bypass behavior"
    Returning `func.HttpResponse` skips response model validation and all
    response serialization options intentionally.

### Pattern E: validated serialization options

```python
class UserOut(BaseModel):
    display_name: str = Field(serialization_alias="displayName")
    nickname: str | None = None


@validate_http(
    response_model=UserOut,
    response_by_alias=False,
    response_exclude_none=True,
    response_exclude_unset=True,
)
def get_user(req: func.HttpRequest) -> UserOut:
    return UserOut(display_name="Ada")
```

This emits `{"display_name": "Ada"}` after validating the result. The options
require `response_model`; `response_exclude_none` and `response_exclude_unset`
do not remove fields from the endpoint response schema.

## Error handling strategies

### Default strategy: standardized envelope

Without custom formatting, parsing/validation errors are emitted as:

```json
{
  "detail": [
    {
      "loc": ["query", "limit"],
      "msg": "Input should be less than or equal to 100",
      "type": "less_than_equal"
    }
  ]
}
```

### Opt-in aggregation across request sources

By default, validation returns the first failing source. Opt in when clients
should receive all independently actionable request errors at once:

```python
@validate_http(
    body=CreateUserBody,
    query=PagingQuery,
    headers=RequestHeaders,
    aggregate_validation_errors=True,
)
def create_user(req: func.HttpRequest) -> dict[str, str]:
    return {"status": "created"}
```

One 422 contains errors in body, query, path, then headers order. Existing
source-prefixed locations, custom formatters, and the envelope version are
unchanged. Invalid JSON remains an immediate 400 rather than being combined
with validation errors.

A runnable, offline-tested comparison of both modes is in the
[aggregation walkthrough](examples/validation_aggregation.md).

### Custom strategy: per-handler `error_formatter`

```python
from typing import Any


def formatter(exc: Exception, status_code: int) -> dict[str, Any]:
    message = str(exc) if status_code < 500 else "Internal Server Error"
    return {
        "error": {
            "code": f"VALIDATION_{status_code}",
            "message": message,
        }
    }


@validate_http(body=CreateUserBody, error_formatter=formatter)
def create_user_custom(req: func.HttpRequest, body: CreateUserBody) -> dict[str, str]:
    return {"name": body.name}
```

### Strategy guidance

- Keep one default format for most handlers.
- Use custom formatters only when external contracts require it.
- Include status-coded machine fields in custom payloads.
- Avoid exposing internal implementation details in `500` errors.

!!! tip "Formatter scope"
    Formatters apply per handler; there is no global registry in this package.

## Custom adapters

Keep the built-in adapter for Pydantic models. Use the existing
[custom adapter guide](adapters.md) and [conformance recipe](examples/custom_adapter.md)
only for a different model backend. An adapter is reused across invocations, so
per-request state must not live on a shared adapter instance.

## Sync and async handlers

<a id="async-handlers"></a>

`@validate_http` supports `async def` handlers directly.
The earlier `def` examples are synchronous; use `async def` for a handler that
awaits I/O. Both paths validate inputs before invoking the handler and apply the
same response handling afterward. Async syntax does not make blocking I/O safe.

```python
import asyncio


class AsyncBody(BaseModel):
    name: str


class AsyncResult(BaseModel):
    message: str


@validate_http(body=AsyncBody, response_model=AsyncResult)
async def async_hello(req: func.HttpRequest, body: AsyncBody) -> AsyncResult:
    await asyncio.sleep(0)
    return AsyncResult(message=f"Hello {body.name}")
```

## Testing validated handlers

You can unit-test decorated handlers by constructing a mocked `HttpRequest`.

```python
import json
from unittest.mock import Mock

from azure.functions import HttpRequest


def make_request(body: bytes, params: dict[str, str] | None = None) -> Mock:
    req = Mock(spec=HttpRequest)
    req.method = "POST"
    req.url = "http://localhost"
    req.get_body.return_value = body
    req.params = params or {}
    req.route_params = {}
    req.headers = {}
    return req


def test_create_user_success() -> None:
    response = create_user(make_request(b'{"name": "Ada", "email": "ada@example.com"}'))
    payload = json.loads(response.get_body().decode())
    assert response.status_code == 200
    assert payload["message"] == "Created Ada"


def test_create_user_validation_error() -> None:
    response = create_user(make_request(b'{"name": "", "email": "bad"}'))
    payload = json.loads(response.get_body().decode())
    assert response.status_code == 422
    assert "detail" in payload
```

!!! note "Test level"
    Use unit tests for validation behavior and integration tests for full
    route wiring inside an Azure Functions host.

## External tool integration

`@validate_http` attaches versioned `endpoint` metadata to the wrapper under
`_azure_functions_metadata`. It does not generate an OpenAPI document itself.
Use the [published-package OpenAPI integration walkthrough](openapi-integration.md)
for a runnable `scan_endpoint_metadata()` handoff, the option mapping and the
distinction between one runtime `response_model` and multi-status documentation.
The [metadata spec](METADATA_SPEC.md) defines the emitted contract; the legacy
`validation` namespace is not the authoritative schema payload.


## Common gotchas

- Empty request body with `body=` configured returns `422`.
- Invalid JSON syntax returns `400`.
- Response shape mismatch with `response_model=` returns `500`.
- First positional parameter must be the request object.
- Naming the first positional parameter `body`/`query`/`path`/`headers` can conflict.

See [Troubleshooting](troubleshooting.md) for issue-by-issue fixes.

## Related pages

- [Strict API boundary models](strict-models.md)
- [Configuration](configuration.md)
- [API Reference](api.md)
- [Architecture](architecture.md)
- [FAQ](faq.md)
- [Basic Validation Example](examples/basic_validation.md)
