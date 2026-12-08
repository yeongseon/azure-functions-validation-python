# OpenAPI integration

Runtime behavior and API documentation have separate owners. Installing
Validation alone does not publish an OpenAPI document or Swagger UI.

## Four distinct concerns

| Concern | Owner | What it does |
| --- | --- | --- |
| Runtime request validation | Validation + configured adapter | Extracts and validates each configured source before the handler runs. |
| Response validation and serialization | Validation + configured adapter | Checks a return value against `response_model`, then encodes it. |
| Endpoint metadata | Validation | Attaches versioned, JSON-compatible hints to the handler at decoration time. |
| OpenAPI schema generation | Optional `azure-functions-openapi` consumer | Combines route bindings and metadata into an OpenAPI document. |

## Mapping decorator options

| Validation option | Runtime meaning | Endpoint/OpenAPI meaning |
| --- | --- | --- |
| `body=Model` | Validate JSON; inject `body` if declared | `request_body` schema; consumer builds `requestBody`. A configured body is required. |
| `query=Model` | Parse query values; inject `query` | Parameter entries with `in: query`. |
| `query_params={...}` | Explicit keyword-only scalar/list inputs | Query parameters from a private generated model; not signature inference. |
| `path=Model` | Validate matched route values | Parameter entries with `in: path`, always required. |
| `headers=Model` | Validate header values; inject `headers` | Singular OpenAPI `in: header`, using inbound names. |
| `response_model=Type` | One declared return-value validation/serialization contract | One fallback success schema, under `status_code` (default 200). |
| `status_code=201` | Static success status for ordinary serialized returns | Success response key `201`, when a response model supplies its schema. |
| `response_by_alias` | Controls validated output names | Controls response schema names. |
| `response_exclude_none`, `response_exclude_unset` | Omit selected output fields | Do not remove fields from the response schema. |
| `error_formatter` | Customize error bodies | Dynamic bodies cannot be safely guessed; default error hints may be omitted. |
| `validation_error_response` | Fixed request-schema error transport/model | Opts into endpoint v2 content maps; not a universal error override. |

`response_model` is **one runtime type contract**, not an OpenAPI map of
status → media type → schema. OpenAPI's `responses=` declarations belong to its
documentation API; they do not add runtime validation for each status here.
Neither keyword is an alias for the other. Keep the packages' supported names.

Dynamic `ResponseSpec` statuses, raw SDK responses and return annotations do not
make Validation's emitted response hints exhaustive. Document additional outcomes
explicitly in your application using the consumer's supported API. Changing the
documentation must not be mistaken for changing runtime behavior.

## Published-package handoff

Executed with Validation **0.18.0**, OpenAPI **0.32.1**, Pydantic **2.14.4** and
SDK **1.26.0** on Python **3.11**. Install both published distributions:

```bash
python -m pip install azure-functions-validation azure-functions-openapi
```

This example scans a real registered endpoint, generates a real document and
invokes the same handler offline. Save it as `check_metadata.py`:

```python
import azure.functions as func
from azure_functions_openapi import generate_openapi_spec
from azure_functions_openapi.bridge import scan_endpoint_metadata
from azure_functions_openapi.registry import OpenAPIRegistry
from pydantic import BaseModel, Field

from azure_functions_validation import validate_http


class CreateUser(BaseModel):
    name: str


class PageQuery(BaseModel):
    limit: int = Field(default=10, ge=1)


class RequestHeaders(BaseModel):
    request_id: str = Field(alias="x-request-id")


class User(BaseModel):
    name: str


app = func.FunctionApp()


@app.route(route="users", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
@validate_http(
    body=CreateUser,
    query=PageQuery,
    headers=RequestHeaders,
    response_model=User,
    status_code=201,
)
def create_user(req: func.HttpRequest, body: CreateUser) -> User:
    return User(name=body.name)


registry = OpenAPIRegistry()
scan_endpoint_metadata(app, registry=registry)
spec = generate_openapi_spec(registry=registry)
operation = spec["paths"]["/api/users"]["post"]
print("body required:", operation["requestBody"]["required"])
print("parameters:", [(p["name"], p["in"], p["required"]) for p in operation["parameters"]])
print("responses:", sorted(operation["responses"]))
handler = app.get_functions()[0].get_user_function()
response = handler(
    func.HttpRequest(
        method="POST",
        url="http://localhost/api/users",
        headers={"x-request-id": "demo"},
        body=b'{"name":"Alice"}',
    )
)
print("runtime:", response.status_code, response.get_body().decode())
```

```bash
python check_metadata.py
```

Actual output:

```text
body required: True
parameters: [('limit', 'query', False), ('x-request-id', 'header', True)]
responses: ['201', '422']
runtime: 201 {"name":"Alice"}
```

The document's `422` hint does not mean every request failure is `422`: malformed
JSON is `400`. This is a fallback description, not an exhaustive response map.
The route binding supplies `/users` and POST; the scan uses the default `/api`
prefix, which must match your host configuration.

## Metadata, not a runtime dependency

The bridge reads `_azure_functions_metadata["endpoint"]` without importing
Validation model classes. Prefer `scan_endpoint_metadata`; the published
consumer's `scan_validation_metadata` is a deprecated alias. The legacy
`validation` namespace is not the authoritative documentation payload.

See [Endpoint Metadata Spec](METADATA_SPEC.md) for v1/v2 field meanings and
[OpenAPI documentation](https://yeongseon.dev/azure-functions-python/openapi/)
for documentation routes, explicit multi-status response declarations and
consumer precedence rules. No keyword rename or migration is introduced here.
