# Azure Functions Validation

[![PyPI](https://img.shields.io/pypi/v/azure-functions-validation.svg)](https://pypi.org/project/azure-functions-validation/)
[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](https://pypi.org/project/azure-functions-validation/)
[![CI](https://github.com/yeongseon/azure-functions-validation-python/actions/workflows/ci-test.yml/badge.svg)](https://github.com/yeongseon/azure-functions-validation-python/actions/workflows/ci-test.yml)
[![Docs](https://img.shields.io/badge/docs-yeongseon.dev-blue)](https://yeongseon.dev/azure-functions-python/validation/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Read this in: [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

Request validation and response serialization for **native Azure Functions Python
v2 HTTP handlers**, using Pydantic models.

## Why this exists

Every HTTP handler needs the same boundary work: parse incoming JSON or URL values,
validate them, turn failures into consistent errors, and serialize a response.
`@validate_http` moves that repeated work out of your business logic.

## Installation

In your app's Python environment, install the **published** distribution:

```bash
python -m pip install azure-functions-validation
```

Azure Functions and Pydantic dependencies are installed with the package.
For a fresh environment and a service-free first run, see
[Quickstart](https://yeongseon.dev/azure-functions-python/validation/getting-started/).

## Before / After

**Before:** each handler owns `req.get_json()`, model validation, separate error
branches and response serialization. Raw Pydantic is enough for a single handler;
you still own its HTTP glue. Catch model errors separately from JSON parsing:
Pydantic's `ValidationError` is also a `ValueError`.

**After:** declare the boundary once and receive a typed model. The complete
example below needs no email extra (`email: str` checks type, not email syntax).

## Quick Start

Save as `function_app.py`:

```python
import azure.functions as func
from pydantic import BaseModel

from azure_functions_validation import validate_http


class CreateUserRequest(BaseModel):
    name: str
    email: str


class CreateUserResponse(BaseModel):
    message: str
    status: str = "success"


app = func.FunctionApp()


@app.route(route="users", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
@validate_http(body=CreateUserRequest, response_model=CreateUserResponse)
def create_user(req: func.HttpRequest, body: CreateUserRequest) -> CreateUserResponse:
    return CreateUserResponse(message=f"Hello {body.name}")
```

Keep `@validate_http` directly below `@app.route`. Plain Pydantic models permit
coercion and ignore unknown fields; choose a
[strict boundary policy](docs/strict-models.md) explicitly when needed.

### What you get

The [offline Quickstart](docs/getting-started.md#step-2-run-your-app-locally)
constructs SDK `HttpRequest` objects and invokes the registered handler. It needs
no host or Azure account. Captured with published Validation **0.18.0**, Pydantic
**2.14.4**, SDK **1.26.0**, Python **3.11**:

Valid JSON `{"name": "Alice", "email": "alice@example.com"}`:

```text
200
{"message":"Hello Alice","status":"success"}
```

Missing required field `{"name": "Alice"}`:

```text
422
{"detail": [{"loc": ["body", "email"], "msg": "Field required", "type": "missing"}], "error_format_version": 1}
```

Malformed JSON `not json`:

```text
400
{"detail": [{"loc": ["body"], "msg": "Invalid JSON", "type": "value_error"}], "error_format_version": 1}
```

This verifies the decorator locally, **not an Azure deployment**. See
[Deployment](docs/deployment.md) for host and cloud verification boundaries.

<a id="verify-locally-and-on-azure"></a>
<a id="local"></a>
<a id="azure"></a>

The [Quickstart](docs/getting-started.md) owns the local verification procedure;
cloud verification remains separate in the deployment guide.

## What it does

- **Request validation:** body, query, path and header models, plus explicit scalar query inputs.
- **Response validation and serialization:** enforce a declared `response_model`.
- **Consistent errors:** default source-prefixed JSON errors and per-handler custom formatting.
- **Sync and async handlers:** one decorator, matching execution paths.
- **Endpoint metadata:** models describe the boundary for optional documentation consumers.

## How it works

Extract inputs → validate models → invoke/await handler → validate and serialize
output → SDK `HttpResponse`. Invalid inputs return before the handler runs.
See the source-verified [Architecture](docs/architecture.md) for failure paths.

## Why not just use Pydantic directly?

Do so when one handler's explicit parsing is enough. Use this package when the
same HTTP error and response handling repeats across endpoints. Pydantic still
owns your model rules; the decorator owns the HTTP boundary around them.

## FastAPI comparison

This package targets native `FunctionApp` routes and bindings. If your application
is already FastAPI hosted through ASGI, keep its router, dependency injection and
validation lifecycle rather than adding this decorator inside it.

## Scope

Python **3.11–3.14**, Pydantic **>=2.11,<3**, Azure Functions Python **v2**.
Published 0.18.0 requires SDK `>=1.21.0,<2` on Python 3.11–3.12 and
`>=1.21.0,<3` on Python 3.13–3.14. Package installability, CI compatibility and
real-Azure certification are different evidence: see
[SDK readiness](docs/azure-functions-2.0-readiness.md).

## What this package does not do

It does not own routing, authentication, deployment, persistence, the legacy v1
`function.json` model, or OpenAPI generation. A single runtime `response_model`
is **not** a multi-status OpenAPI response map. Read
[OpenAPI integration](docs/openapi-integration.md) before combining packages.

## Status codes and controlled errors

For success statuses, controlled `HttpError`, response overrides and custom error
bodies, use the [response and error guide](docs/usage.md#response-validation-patterns).
Returning a raw SDK `HttpResponse` intentionally bypasses response validation.

## When to use

Use it for JSON/URL/header contracts on native HTTP-triggered Functions when you
want consistent boundaries across handlers. Do not use it as an email validator,
auth layer, web framework, or substitute for host/cloud integration tests.

## Package names

- PyPI: `azure-functions-validation`
- Import: `azure_functions_validation`
- Repository: `azure-functions-validation-python`

## Documentation

- [Quickstart](docs/getting-started.md): one runnable first endpoint.
- [Usage](docs/usage.md): body / query / path / headers / responses / errors / adapters / async.
- [Pydantic behavior](docs/pydantic-behavior.md): executed boundary observations.
- [OpenAPI integration](docs/openapi-integration.md) and [metadata convention](docs/METADATA_SPEC.md).
- [Configuration](docs/configuration.md), [API reference](https://yeongseon.dev/azure-functions-python/validation/api/)
  and [troubleshooting](docs/troubleshooting.md).
- [Examples](examples/README.md): focused recipes retain their distinct smoke coverage.

## Ecosystem

Part of the **Azure Functions Python DX Toolkit**. Validation owns runtime
validation and serialization; [azure-functions-openapi](https://github.com/yeongseon/azure-functions-openapi-python)
owns schema generation and Swagger UI. The
[cookbook](https://github.com/yeongseon/azure-functions-cookbook-python) shows downstream recipes.
Each repository owns its own verification and release cycle.

## For AI Coding Assistants

[llms.txt](llms.txt) indexes the API; [llms-full.txt](llms-full.txt) includes deeper
reference material. Check installed package versions before copying options.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup and checks. Unclaimed issues may
be started without advance assignment; check labels, claims and linked PRs first.
`good first issue` and `help wanted` work is reserved for outside contributors.

## Disclaimer

Independent community project, not affiliated with, endorsed by, or maintained
by Microsoft. Azure and Azure Functions are Microsoft trademarks.

## License

MIT
