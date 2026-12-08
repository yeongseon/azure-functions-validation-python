# Getting Started

Replace per-handler JSON parsing with a Pydantic request model and a validated
response. This first run needs no Azure account, Functions host, or paid resources.
It targets native Azure Functions Python **v2** handlers, not FastAPI/ASGI.

## Prerequisites

Use Python **3.11–3.14** and a fresh environment. Install the published package,
not an editable checkout:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install azure-functions-validation
```

The package installs Azure Functions and Pydantic dependencies. No email-validation
extra is needed: `email: str` below checks the type, **not email syntax**.
See [Installation](installation.md) for dependency bounds.

## Before: parsing and validation in each handler

With raw Pydantic, your handler must parse JSON, catch malformed input and model
errors separately, choose an error envelope, then serialize the response.
Pydantic's `ValidationError` is a `ValueError` subclass, so a broad `except
ValueError` around both parsing and model validation can misclassify errors.

For comparison, after defining the models in Step 1, the manual equivalent is:

```python
from pydantic import ValidationError


def create_user_manual(req: func.HttpRequest) -> func.HttpResponse:
    try:
        data = req.get_json()
    except ValueError:
        return func.HttpResponse("Invalid JSON", status_code=400)
    try:
        body = CreateUserRequest.model_validate(data)
    except ValidationError:
        return func.HttpResponse("Invalid user", status_code=422)
    result = CreateUserResponse(message=f"Hello {body.name}")
    return func.HttpResponse(result.model_dump_json(), mimetype="application/json")
```

This deliberately simple manual version uses plain-text errors; the decorated
version below supplies the consistent JSON envelope instead.

## Step 1: Add your first validated handler

Save this as `function_app.py`. The decorator owns that repeated boundary work;
the handler receives a validated model.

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

<a id="why-this-works"></a>

`body=` validates incoming JSON; `response_model=` validates and serializes the
return value. Keep `@validate_http` immediately below `@app.route`. The request
parameter remains worker-visible; `body` is injected by this package.

## Step 2: Run your app locally

For this first check, **invoke the registered handler locally**, without starting
a host. Save the following beside `function_app.py` as `check_request.py`:

```python
import azure.functions as func

from function_app import app

handler = app.get_functions()[0].get_user_function()

for payload in (
    b'{"name": "Alice", "email": "alice@example.com"}',
    b'{"name": "Alice"}',
    b"not json",
):
    request = func.HttpRequest(
        method="POST",
        url="http://localhost/api/users",
        headers={"Content-Type": "application/json"},
        body=payload,
    )
    response = handler(request)
    print(response.status_code)
    print(response.get_body().decode())
```

```bash
python check_request.py
```

<a id="step-3-test-with-curl-valid-request"></a>

## Valid request

The offline check above is the reproducible first run. Its valid request returns:

```text
200
{"message":"Hello Alice","status":"success"}
```

<a id="step-4-test-with-curl-validation-error"></a>

## Invalid request

The second request omits the required `email` field. Actual output:

```text
422
{"detail": [{"loc": ["body", "email"], "msg": "Field required", "type": "missing"}], "error_format_version": 1}
```

Malformed JSON (the third request) is distinct from a model validation failure:

```text
400
{"detail": [{"loc": ["body"], "msg": "Invalid JSON", "type": "value_error"}], "error_format_version": 1}
```

These are real outputs from published `azure-functions-validation==0.18.0`,
Pydantic `2.14.4`, and `azure-functions==1.26.0` on Python 3.11. JSON whitespace
can differ between serialization paths; client code should parse JSON.
This verifies the decorator and SDK objects, **not host indexing or deployed Azure**.
For HTTP hosting and requests, continue to [Basic validation](examples/basic_validation.md)
and [Deployment](deployment.md).

## Step 5: Understand status code behavior

- `200`: valid return value with the default success status.
- `400`: malformed JSON.
- `422`: invalid request data, including an empty configured body.
- `500`: response validation/serialization failure, with sanitized details.

Body-policy and custom error options can add other outcomes. See
[Configuration](configuration.md), not a guessed universal status-code table.

## Optional: Customize error responses

Start with the default envelope; use [Custom errors](usage.md#error-handling-strategies)
when your client contract needs a different body, status, or media type.

## Optional: Validate query/path/headers too

The [Usage guide](usage.md) is organized by request body, query, path, headers,
response handling, errors, adapters, and sync/async execution. These are separate
sources, not replacements for Azure's route or authentication configuration.

## Troubleshooting checkpoints

Use Pydantic v2 models, the documented decorator order, and the same environment
for installation and invocation. An empty body is not an empty JSON object.
Plain models allow coercion and ignore unknown fields; they are not strict API
boundaries by default. See [Pydantic behavior](pydantic-behavior.md) and
[Troubleshooting](troubleshooting.md).

## Next steps

1. [Usage](usage.md): choose the input sources your endpoint needs.
2. [Pydantic behavior](pydantic-behavior.md): required fields, coercion and output.
3. [OpenAPI integration](openapi-integration.md): turn metadata into documentation.
4. [API Reference](api.md): exact public signatures.
