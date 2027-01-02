# Usage

## Basic validation path

Start with the runnable [Quickstart](getting-started.md), then add only the
boundary your endpoint needs:

1. [Validate a JSON body](#baseline-pattern).
2. [Validate query parameters](#query-only).
3. [Validate and serialize the response](#response-validation-patterns).
4. [Understand default errors](#error-handling-strategies).

You do not need a custom adapter, formatter, metadata consumer or OpenAPI package
for this path. [Advanced patterns and integrations](#advanced-patterns-and-integrations)
are optional next steps, not installation prerequisites.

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

Keep `@validate_http` immediately below `@app.route`. The decorator parses and
validates inputs, calls the handler, validates the response, then serializes it
into an SDK `HttpResponse`. The handler receives the model through the parameter
named `body`; `email: str` checks type, not email syntax.

## Input source patterns

### Body only

Use `body=Model` for JSON payload data. If you do not need a response contract,
omit `response_model`:

```python
@validate_http(body=CreateUserBody)
def handler(req: func.HttpRequest, body: CreateUserBody) -> dict[str, str]:
    return {"name": body.name}
```

For validation involving multiple fields in a nested body model, see
[Nested model validator](pydantic-behavior.md#nested-model-validator).

### Query only

URL values arrive as strings. A normal Pydantic model parses them into typed
values and applies constraints:

```python
class ListQuery(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


@validate_http(query=ListQuery)
def list_items(req: func.HttpRequest, query: ListQuery) -> dict[str, int]:
    return {"limit": query.limit, "offset": query.offset}
```

`?limit=10` produces `{"limit":10,"offset":0}` with status `200`.
`?limit=101` returns `422` before the handler runs. Body and query validation
can be combined by declaring both options and both named parameters.

## Response validation patterns

Declare `response_model=Model` to validate the return value and serialize JSON.
The baseline above returns a model instance; dictionaries and lists can also
be validated against a declared response model. A mismatch returns a sanitized
`500`, not a successful invalid payload.

Returning a raw `func.HttpResponse` intentionally bypasses response validation
and serialization options. Use it only when you want to own that HTTP response.

<a id="pattern-a-model-instance-return"></a>
<a id="pattern-b-dict-return-validated-against-model"></a>
<a id="pattern-c-list-response-model"></a>
<a id="pattern-d-bypass-with-httpresponse"></a>

For model, dictionary and list contracts, see the
[response model reference](configuration.md#response_model).

## Error handling strategies

### Default strategy: standardized envelope

Keep the default error formatter for the basic path. Request errors return JSON
with source-prefixed locations; malformed JSON is `400`, invalid or missing
request data is `422`, and response failures are sanitized `500` errors.

The [Quickstart invalid-request outputs](getting-started.md#invalid-request)
are the canonical basic error examples, including `detail` and
`error_format_version`. See the [error format reference](api.md#error-response-shape-reference)
for the contract rather than maintaining a second envelope here.

## Advanced patterns and integrations

Continue only when an endpoint needs one of these capabilities. Each topic links
to its existing canonical guide or reference; no additional package is needed
unless that integration explicitly calls for it.

### Strict API boundary models

<a id="strict-api-boundary-models"></a>

Plain models allow coercion and ignore unknown fields. Choose a policy in
[Strict API boundary models](strict-models.md); do not blindly reuse a strict
JSON model for string-valued query, path or header inputs.

### Additional input sources

<a id="scalar-query-inputs-without-a-model"></a>
<a id="path-only"></a>
<a id="headers-only"></a>
<a id="combining-body-query-headers"></a>

- [Scalar query declarations](configuration.md#query_params): explicit
  keyword-only inputs, repeated values and defaults without a query model.
- [Path models](configuration.md#path) and [header models](configuration.md#headers):
  typed route values and header aliases.
- [Query/path/header recipe](examples/query_validation.md): combine sources
  while leaving routing and authentication to Azure Functions.
- [Body policies](examples/body_policies.md): opt-in body-size and JSON media-type
  checks; these do not replace host transport limits.

### Per-return status and headers without bypassing validation

<a id="pattern-e-validated-serialization-options"></a>

- [Response overrides](examples/response_overrides.md): `ResponseSpec` supplies
  per-return status and headers without bypassing validation.
- [Serialization configuration](configuration.md#response_model): alias and
  exclusion options for declared response models.
- [Status codes](configuration.md#status_code) and [controlled HTTP errors](api.md#httperror-reference):
  distinguish successful returns from deliberate application errors.

### Choosing an error strategy

<a id="choosing-an-error-strategy"></a>
<a id="opt-in-aggregation-across-request-sources"></a>
<a id="custom-strategy-per-handler-error_formatter"></a>
<a id="strategy-guidance"></a>

- [Error aggregation](examples/validation_aggregation.md): collect independent
  request-source failures instead of stopping at the first failing source.
- [Custom error handler](examples/custom_error_handler.md): use a formatter only
  when a client contract requires a different representation.
- [Fixed error response contracts](configuration.md#validation_error_response):
  configure status, media type and schema; dynamic formatter outcomes need
  explicit application documentation.

### Custom adapters

<a id="custom-adapters"></a>

Keep the built-in adapter for Pydantic models. For another model backend, use
the [adapter contract](adapters.md) and existing
[conformance recipe](examples/custom_adapter.md). Adapter instances are shared
across invocations; do not keep per-request state on them.

### Sync and async handlers

<a id="sync-and-async-handlers"></a>
<a id="async-handlers"></a>

Use `def` for synchronous handlers and `async def` when awaiting I/O. Both apply
the same validation and response handling; async syntax does not make blocking
I/O safe. See the [async validation recipe](examples/async_validation.md).

### Testing validated handlers

<a id="testing-validated-handlers"></a>

Construct SDK requests as in the [offline Quickstart](getting-started.md#step-2-run-your-app-locally),
or use the [MockHttpRequest testing recipe](examples/mock_request_testing.md).
Direct invocation checks decorator behavior, not host indexing or deployed Azure.

### External tool integration

<a id="external-tool-integration"></a>

Validation attaches versioned endpoint metadata but does not generate OpenAPI.
Use the [OpenAPI integration walkthrough](openapi-integration.md) for the handoff
and the [metadata specification](METADATA_SPEC.md) for the emitted contract.
Neither is required for basic request/response validation.

### `request_model` shorthand (deprecated)

<a id="request_model-shorthand-deprecated"></a>

`request_model` is a deprecated alias that injects `req_model` and emits a
`DeprecationWarning`. Prefer `body=` and the parameter name `body`.
See [compatibility configuration](configuration.md#request_model-deprecated) for restrictions.

## Common gotchas

- Empty configured body is not an empty JSON object; it fails validation.
- Model injection uses the names `body`, `query`, `path` and `headers`, not type alone.
- The first positional parameter is the request object, not an injected model.
- Host routing and authentication remain separate from this decorator.

See [Troubleshooting](troubleshooting.md) for issue-by-issue fixes.

## Related pages

- [Quickstart](getting-started.md)
- [Pydantic behavior](pydantic-behavior.md)
- [Configuration](configuration.md)
- [API Reference](api.md)
- [Basic Validation Example](examples/basic_validation.md)
