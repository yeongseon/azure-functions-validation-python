# Pydantic behavior at the HTTP boundary

`@validate_http` uses the configuration and types in your models; it does not
inherit FastAPI defaults. The observations below were executed with published
Validation **0.18.0**, Pydantic **2.14.4**, SDK **1.26.0**, Python **3.11**, using
real `HttpRequest` objects without an Azure host.

## Required, optional and nullable

| Field declaration | May be omitted? | Accepts JSON `null`? |
| --- | --- | --- |
| `name: str` | No | No |
| `nickname: str \| None` | No | Yes |
| `note: str \| None = None` | Yes | Yes |

An annotation allowing `None` does not supply a default. In the executed body
model, omitting `nickname` produced HTTP `422` with this complete body:

```json
{"detail": [{"loc": ["body", "nickname"], "msg": "Field required", "type": "missing"}], "error_format_version": 1}
```

## Input aliases and nested models

These are the request models used for the checks on this page:

```python
from pydantic import BaseModel, Field


class Address(BaseModel):
    postcode: int


class Payload(BaseModel):
    name: str = Field(validation_alias="displayName")
    nickname: str | None
    note: str | None = None
    address: Address
```

With `body=Payload`, `{"displayName":"Alice","nickname":null,"address":{"postcode":"123"}}`
passes: the nested postcode becomes integer `123`. Supplying `name` instead of
the inbound alias, and a nonnumeric postcode, produced HTTP `422`:

```json
{"detail": [{"loc": ["body", "displayName"], "msg": "Field required", "type": "missing"}, {"loc": ["body", "address", "postcode"], "msg": "Input should be a valid integer, unable to parse string as an integer", "type": "int_parsing"}], "error_format_version": 1}
```

This demonstrates field-level nested validation, not a cross-field validator.

## Nested model validator

A nested model can also validate a relationship between fields. The following
handler uses a Pydantic after-validator, which runs after its fields have been
validated. The example below was executed against the source checkout
(Validation **0.18.1**, Pydantic **2.14.4**, SDK **1.26.0**, Python **3.11**)
using real SDK requests, without an Azure host.

```python
import json
from typing import Self

import azure.functions as func
from pydantic import BaseModel, model_validator

from azure_functions_validation import validate_http


class TimeRange(BaseModel):
    start: int
    end: int

    @model_validator(mode="after")
    def check_order(self) -> Self:
        if self.end <= self.start:
            raise ValueError("end must be greater than start")
        return self


class Booking(BaseModel):
    window: TimeRange


@validate_http(body=Booking)
def create_booking(req: func.HttpRequest, body: Booking) -> dict[str, int]:
    return {"duration": body.window.end - body.window.start}


def request(payload: dict[str, dict[str, int]]) -> func.HttpResponse:
    return create_booking(
        func.HttpRequest(
            method="POST",
            url="/api/booking",
            body=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
    )
```

Calling `request({"window": {"start": 2, "end": 5}})` returned HTTP `200`:

```json
{"duration": 3}
```

Calling `request({"window": {"start": 5, "end": 2}})` returned HTTP `422`:

```json
{"detail": [{"loc": ["body", "window"], "msg": "Value error, end must be greater than start", "type": "value_error"}], "error_format_version": 1}
```

The error belongs to the nested model as a whole, not only to `start` or
`end`. The decorator prefixes the Pydantic location with `body` and returns
the standardized envelope, not a traceback. See Pydantic's
[model validator documentation](https://docs.pydantic.dev/latest/concepts/validators/#model-validators).

## Strictness and unknown fields

Plain models permit coercion and ignore extra fields. A body model with
`model_config = ConfigDict(strict=True, extra="forbid")` and `count: int`
rejects `{"count":"1","extra":true}` with HTTP `422`:

```json
{"detail": [{"loc": ["body", "count"], "msg": "Input should be a valid integer", "type": "int_type"}, {"loc": ["body", "extra"], "msg": "Extra inputs are not permitted", "type": "extra_forbidden"}], "error_format_version": 1}
```

Query, path and header values arrive as strings. Do not copy model-wide
strictness from a JSON body onto those sources without checking the result.
[Strict API boundary models](strict-models.md) contains the detailed policy.

## Serialization is a separate step

`response_model` validates the return value, then serializes through the declared
type. In the executed model with `name: str`, `joined: date`, `note: str | None = None`
and `response_exclude_none=True`, the response was HTTP `200`:

```json
{"name":"Alice","joined":"2026-12-07"}
```

The date became a JSON string; the `None` field was omitted. Returning a dict
missing required `joined` instead produced HTTP `500`, not a client `422`:

```json
{"detail": [{"loc": [], "msg": "Internal Server Error", "type": "server_error"}], "error_format_version": 1}
```

See the existing [response options](usage.md#pattern-e-validated-serialization-options).
A new focused response-alias walkthrough belongs to the active external
contribution [#673](https://github.com/yeongseon/azure-functions-validation-python/issues/673),
not a competing example here.

## Error aggregation

Pydantic can report multiple errors inside one source (as above). Cross-source
collection is a separate decorator option: `aggregate_validation_errors=True`.
For an invalid strict integer body and a missing query `limit`, the executed
response was HTTP `422`:

```json
{"detail": [{"loc": ["body", "count"], "msg": "Input should be a valid integer", "type": "int_type"}, {"loc": ["query", "limit"], "msg": "Field required", "type": "missing"}], "error_format_version": 1}
```

The default stops at the first failing source. Aggregation visits body, query,
path, then headers; malformed JSON still stops immediately. See the
[existing aggregation recipe](examples/validation_aggregation.md).

## Empty body and HTTP 204

An empty byte body with `body=` configured produced HTTP `422`:

```json
{"detail": [{"loc": ["body"], "msg": "Field required", "type": "missing"}], "error_format_version": 1}
```

This differs from JSON `null` or `{}`. Optional **fields** do not make the entire
configured body optional.

A handler with no response model returning plain `None` produced status `204`
and `b''` (no response bytes). This is not JSON `null`. Returning an SDK
`HttpResponse` intentionally bypasses response validation/serialization.
For existing override rules see [response handling](usage.md#response-validation-patterns).
The separate `ResponseSpec(content=None)` precedence example remains reserved in
[#665](https://github.com/yeongseon/azure-functions-validation-python/issues/665).
