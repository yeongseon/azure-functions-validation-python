"""Tests for the ``endpoint`` namespace written by ``validate_http`` (issue #272).

These assert that the decorator emits ``_azure_functions_metadata["endpoint"]``
alongside the existing ``validation`` namespace, that the payload validates
against the shipped ``endpoint.schema.json`` for every model combination, and
that the SPEC canonicalization rules (aliases, request/response mode, $defs,
request_body_required) are honoured.
"""

from __future__ import annotations

from collections.abc import Mapping
import json
from typing import Annotated, Any, cast

import azure.functions as func
import jsonschema
from pydantic import BaseModel, Field
import pytest

from azure_functions_validation import ValidationErrorResponse, validate_http
from azure_functions_validation._endpoint import (
    ENDPOINT_NAMESPACE,
    build_endpoint_metadata,
)
from azure_functions_validation._metadata import METADATA_ATTR, NAMESPACE
from azure_functions_validation.schemas import (
    ENDPOINT_METADATA_VERSION,
    _contains_ref,
    assert_defs_present_if_ref_used,
    load_endpoint_schema,
)

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class Address(BaseModel):
    street: str
    city: str


class CreateUser(BaseModel):
    name: str = Field(alias="fullName")
    email: str
    address: Address
    nickname: str | None = None


class AllOptional(BaseModel):
    a: str = "x"
    b: int = 0


class UserResponse(BaseModel):
    id: int
    name: str = Field(serialization_alias="displayName")


class ListQuery(BaseModel):
    limit: int = 10
    cursor: str | None = None


class PathParams(BaseModel):
    user_id: int


class Headers(BaseModel):
    x_token: str = Field(alias="x-token")


def _endpoint_of(handler: Any) -> dict[str, Any]:
    meta = getattr(handler, METADATA_ATTR)
    return cast("dict[str, Any]", meta[ENDPOINT_NAMESPACE])


def _validate(payload: Mapping[str, Any]) -> None:
    jsonschema.validate(payload, load_endpoint_schema())


# ---------------------------------------------------------------------------
# Namespace presence / backward compat
# ---------------------------------------------------------------------------


class TestNamespaceEmission:
    def test_both_namespaces_written(self) -> None:
        @validate_http(body=CreateUser, response_model=UserResponse)
        def handler(req: func.HttpRequest, body: CreateUser) -> UserResponse:
            return UserResponse(id=1, name=body.name)

        meta = getattr(handler, METADATA_ATTR)
        assert NAMESPACE in meta
        assert ENDPOINT_NAMESPACE in meta

    def test_version_matches_constant(self) -> None:
        @validate_http(body=CreateUser)
        def handler(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        assert _endpoint_of(handler)["version"] == ENDPOINT_METADATA_VERSION


# ---------------------------------------------------------------------------
# Schema validity across combinations
# ---------------------------------------------------------------------------


class TestSchemaValidity:
    def test_body_only(self) -> None:
        @validate_http(body=CreateUser)
        def handler(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        _validate(_endpoint_of(handler))

    def test_full_combination(self) -> None:
        @validate_http(
            body=CreateUser,
            query=ListQuery,
            path=PathParams,
            headers=Headers,
            response_model=UserResponse,
            status_code=201,
        )
        def handler(req: func.HttpRequest, body: CreateUser) -> UserResponse:
            return UserResponse(id=1, name=body.name)

        payload = _endpoint_of(handler)
        _validate(payload)
        assert set(payload["responses"]) == {"201", "400", "422"}

    def test_no_models(self) -> None:
        @validate_http()
        def handler(req: func.HttpRequest) -> Any:
            return {}

        payload = _endpoint_of(handler)
        _validate(payload)
        assert payload["request_body"] is None
        assert payload["request_body_required"] is False
        assert payload["parameters"] == []
        assert payload["responses"] is None


# ---------------------------------------------------------------------------
# 422 validation-error response (issue #283)
# ---------------------------------------------------------------------------


class TestValidationErrorResponse:
    def test_body_only_emits_422(self) -> None:
        @validate_http(body=CreateUser)
        def handler(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        payload = _endpoint_of(handler)
        _validate(payload)
        assert set(payload["responses"]) == {"400", "422"}

    def test_query_only_emits_422(self) -> None:
        @validate_http(query=ListQuery)
        def handler(req: func.HttpRequest) -> Any:
            return {}

        assert set(_endpoint_of(handler)["responses"]) == {"422"}

    def test_success_and_422_coexist(self) -> None:
        @validate_http(body=CreateUser, response_model=UserResponse, status_code=201)
        def handler(req: func.HttpRequest, body: CreateUser) -> UserResponse:
            return UserResponse(id=1, name=body.name)

        assert set(_endpoint_of(handler)["responses"]) == {"201", "400", "422"}

    def test_response_model_only_has_no_422(self) -> None:
        @validate_http(response_model=UserResponse)
        def handler(req: func.HttpRequest) -> UserResponse:
            return UserResponse(id=1, name="a")

        assert set(_endpoint_of(handler)["responses"]) == {"200"}

    def test_no_models_has_no_responses(self) -> None:
        @validate_http()
        def handler(req: func.HttpRequest) -> Any:
            return {}

        assert _endpoint_of(handler)["responses"] is None

    def test_422_schema_matches_detail_envelope(self) -> None:
        @validate_http(body=CreateUser)
        def handler(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        schema = _endpoint_of(handler)["responses"]["422"]["schema"]
        assert schema["required"] == ["detail"]
        assert schema["properties"]["error_format_version"]["const"] == 1
        item = schema["properties"]["detail"]["items"]
        assert set(item["required"]) == {"loc", "msg", "type"}
        # Self-contained: no $ref, so the $defs-if-$ref rule is a no-op.
        assert "$ref" not in json.dumps(schema)
        assert_defs_present_if_ref_used(schema)

    def test_422_schema_is_fresh_copy_per_handler(self) -> None:
        @validate_http(body=CreateUser)
        def handler_a(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        @validate_http(body=CreateUser)
        def handler_b(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        schema_a = _endpoint_of(handler_a)["responses"]["422"]["schema"]
        schema_b = _endpoint_of(handler_b)["responses"]["422"]["schema"]
        schema_a["properties"]["detail"]["_marker"] = True
        assert "_marker" not in schema_b["properties"]["detail"]

    @pytest.mark.parametrize(
        ("raw_body", "status"),
        [(b'{"fullName": "x", "email": "e", "address": {"street": "s"}}', "422"), (b"{", "400")],
    )
    def test_documented_schema_matches_real_error_body(self, raw_body: bytes, status: str) -> None:
        @validate_http(body=CreateUser)
        def handler(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        request = func.HttpRequest(
            method="POST",
            url="/api/users",
            headers={"Content-Type": "application/json"},
            body=raw_body,
        )
        response = handler(request)

        assert str(response.status_code) == status
        documented = _endpoint_of(handler)["responses"][status]["schema"]
        body = json.loads(response.get_body())
        jsonschema.validate(body, documented)
        # jsonschema tolerates extra keys, so also require every emitted key to be documented.
        assert set(body) == set(documented["properties"])


# ---------------------------------------------------------------------------
# Canonicalization rules
# ---------------------------------------------------------------------------


class TestCanonicalization:
    def test_request_body_keeps_defs_and_ref(self) -> None:
        @validate_http(body=CreateUser)
        def handler(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        rb = _endpoint_of(handler)["request_body"]
        assert "$defs" in rb
        assert "Address" in rb["$defs"]
        # Structural invariant holds.
        assert_defs_present_if_ref_used(rb)

    def test_request_body_uses_alias(self) -> None:
        @validate_http(body=CreateUser)
        def handler(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        rb = _endpoint_of(handler)["request_body"]
        assert "fullName" in rb["properties"]
        assert "name" not in rb["properties"]

    def test_request_body_required_true_when_field_required(self) -> None:
        @validate_http(body=CreateUser)
        def handler(req: func.HttpRequest, body: CreateUser) -> Any:
            return {}

        assert _endpoint_of(handler)["request_body_required"] is True

    def test_request_body_required_true_when_all_optional(self) -> None:
        @validate_http(body=AllOptional)
        def handler(req: func.HttpRequest, body: AllOptional) -> Any:
            return {}

        assert _endpoint_of(handler)["request_body_required"] is True

    def test_path_parameter_always_required(self) -> None:
        @validate_http(path=PathParams)
        def handler(req: func.HttpRequest) -> Any:
            return {}

        params = _endpoint_of(handler)["parameters"]
        assert params == [
            {
                "name": "user_id",
                "in": "path",
                "required": True,
                "schema": {"type": "integer", "title": "User Id"},
            }
        ]

    def test_query_optional_parameter_not_required(self) -> None:
        @validate_http(query=ListQuery)
        def handler(req: func.HttpRequest) -> Any:
            return {}

        params = {p["name"]: p for p in _endpoint_of(handler)["parameters"]}
        assert params["limit"]["required"] is False
        assert params["cursor"]["required"] is False
        assert all(p["in"] == "query" for p in params.values())

    def test_header_parameter_uses_alias(self) -> None:
        @validate_http(headers=Headers)
        def handler(req: func.HttpRequest) -> Any:
            return {}

        params = _endpoint_of(handler)["parameters"]
        assert params[0]["name"] == "x-token"
        assert params[0]["in"] == "header"

    def test_response_uses_serialization_mode(self) -> None:
        @validate_http(response_model=UserResponse)
        def handler(req: func.HttpRequest) -> UserResponse:
            return UserResponse(id=1, name="a")

        responses = _endpoint_of(handler)["responses"]
        assert set(responses) == {"200"}
        assert responses["200"]["schema"]["properties"].keys() == {"id", "displayName"}

    def test_response_schema_uses_field_names_when_aliases_disabled(self) -> None:
        @validate_http(response_model=UserResponse, response_by_alias=False)
        def handler(req: func.HttpRequest) -> UserResponse:
            return UserResponse(id=1, name="a")

        schema = _endpoint_of(handler)["responses"]["200"]["schema"]

        assert schema["properties"].keys() == {"id", "name"}


# ---------------------------------------------------------------------------
# builder unit coverage (non-model inputs)
# ---------------------------------------------------------------------------


class _Config:
    def __init__(self, **kw: Any) -> None:
        self.body = kw.get("body")
        self.query = kw.get("query")
        self.path = kw.get("path")
        self.headers = kw.get("headers")
        self.response_model = kw.get("response_model")
        self.success_status_code = kw.get("success_status_code", 200)


class TestBuilderDirect:
    def test_non_model_inputs_are_ignored(self) -> None:
        payload = build_endpoint_metadata(
            _Config(body="not a model", query=None, response_model=object())
        )
        _validate(payload)
        assert payload["request_body"] is None
        assert payload["parameters"] == []
        assert payload["responses"] is None

    def test_falsy_status_code_defaults_to_200(self) -> None:
        payload = build_endpoint_metadata(
            _Config(response_model=UserResponse, success_status_code=0)
        )
        assert set(payload["responses"] or {}) == {"200"}

    def test_nested_model_param_attaches_defs(self) -> None:
        class NestedQuery(BaseModel):
            addr: Address

        payload = build_endpoint_metadata(_Config(query=NestedQuery))
        _validate(payload)
        schema = payload["parameters"][0]["schema"]
        assert "$defs" in schema
        assert_defs_present_if_ref_used(schema)


class TestContainsRef:
    def test_ref_nested_in_list(self) -> None:
        node = {"anyOf": [{"type": "null"}, {"$ref": "#/$defs/Address"}]}
        assert _contains_ref(node) is True

    def test_no_ref_in_nested_dict(self) -> None:
        node = {"type": "object", "properties": {"name": {"type": "string"}}}
        assert _contains_ref(node) is False

    def test_scalar_is_not_a_ref(self) -> None:
        assert _contains_ref("string") is False
        assert _contains_ref(42) is False


def test_scalar_query_endpoint_validation_schema() -> None:
    @validate_http(
        query_params={
            "page": Annotated[
                int, Field(ge=1, validation_alias="page-size", serialization_alias="out")
            ],
            "cursor": int | None,
            "tags": list[str],
        }
    )
    def handler(
        req: func.HttpRequest, *, cursor: int | None, tags: list[str], page: int = 1
    ) -> None:
        pass

    payload = _endpoint_of(handler)
    _validate(payload)
    params = {item["name"]: item for item in payload["parameters"]}
    assert set(params) == {"page-size", "cursor", "tags"}
    assert params["page-size"]["required"] is False
    assert params["page-size"]["schema"]["default"] == 1
    assert params["page-size"]["schema"]["minimum"] == 1
    assert params["cursor"]["required"] is True
    assert params["cursor"]["schema"]["anyOf"] == [{"type": "integer"}, {"type": "null"}]
    assert params["tags"]["schema"]["items"] == {"type": "string"}
    assert all(item["in"] == "query" for item in params.values())
    assert set(payload["responses"]) == {"422"}
    assert getattr(handler, METADATA_ATTR)["validation"]["query"] is None


def test_custom_formatter_omits_unknown_request_error() -> None:
    @validate_http(
        body=CreateUser,
        response_model=UserResponse,
        error_formatter=lambda exc, status: {"custom": True},
    )
    def handler(req: func.HttpRequest) -> None:
        pass

    payload = _endpoint_of(handler)
    _validate(payload)
    assert payload["version"] == 1
    assert set(payload["responses"]) == {"200"}


@pytest.mark.parametrize("media", ["application/json", "application/problem+json"])
def test_fixed_400_metadata_includes_malformed_variant(media: str) -> None:
    @validate_http(
        body=CreateUser,
        response_model=UserResponse | None,
        error_formatter=lambda exc, status: {"id": 1, "name": "bad"},
        validation_error_response=ValidationErrorResponse(
            status_code=400, media_type=media, response_model=UserResponse
        ),
    )
    def handler(req: func.HttpRequest) -> None:
        pass

    payload = _endpoint_of(handler)
    _validate(payload)
    assert payload["version"] == 2
    assert payload["responses"]["204"] == {"content": {}}
    assert "application/json" in payload["responses"]["200"]["content"]
    content = payload["responses"]["400"]["content"]
    assert content["application/json"]["schema"] == {}
    if media != "application/json":
        assert content[media]["schema"]["properties"].keys() == {"id", "displayName"}


def test_fixed_status_default_envelope_and_namespace_preservation() -> None:
    def original(req: func.HttpRequest) -> None:
        pass

    foreign = {"version": 4, "owned": [1]}
    setattr(original, METADATA_ATTR, {"foreign": foreign})
    handler = validate_http(
        body=CreateUser, validation_error_response=ValidationErrorResponse(status_code=400)
    )(original)
    payload = _endpoint_of(handler)
    _validate(payload)
    schema = payload["responses"]["400"]["content"]["application/json"]["schema"]
    assert schema["required"] == ["detail"]
    assert getattr(handler, METADATA_ATTR)["foreign"] is foreign
    assert getattr(original, METADATA_ATTR) == {"foreign": foreign}


def test_fixed_without_model_uses_unknown_custom_shape() -> None:
    @validate_http(
        query=ListQuery,
        error_formatter=lambda exc, status: {},
        validation_error_response=ValidationErrorResponse(status_code=409),
    )
    def handler(req: func.HttpRequest) -> None:
        pass

    payload = _endpoint_of(handler)
    _validate(payload)
    assert payload["responses"] == {"409": {"content": {"application/json": {"schema": {}}}}}


def test_fixed_without_request_models_has_no_fabricated_error() -> None:
    @validate_http(validation_error_response=ValidationErrorResponse())
    def handler(req: func.HttpRequest) -> None:
        pass

    assert _endpoint_of(handler)["version"] == 2
    assert _endpoint_of(handler)["responses"] is None


def test_fixed_unknown_adapter_shape_is_not_standard_envelope() -> None:
    from azure_functions_validation import PydanticAdapter

    class Custom(PydanticAdapter):
        def format_error(self, exc: Exception) -> dict[str, Any]:
            return {"custom": str(exc)}

    @validate_http(
        body=CreateUser,
        adapter=Custom(),
        validation_error_response=ValidationErrorResponse(status_code=409),
    )
    def handler(req: func.HttpRequest) -> None:
        pass

    assert _endpoint_of(handler)["responses"]["409"]["content"]["application/json"]["schema"] == {}


def _post(handler: Any, raw_body: bytes) -> func.HttpResponse:
    request = func.HttpRequest(
        method="POST",
        url="/api/users",
        headers={"Content-Type": "application/json"},
        body=raw_body,
    )
    return cast("func.HttpResponse", handler(request))


def test_custom_adapter_error_shape_is_not_documented_as_default_envelope() -> None:
    from azure_functions_validation import PydanticAdapter

    class Custom(PydanticAdapter):
        def format_error(self, exc: Exception) -> dict[str, Any]:
            return {"problem": str(exc)}

    @validate_http(body=CreateUser, adapter=Custom())
    def handler(req: func.HttpRequest, body: CreateUser) -> Any:
        return {}

    response = _post(handler, b"{")
    assert response.status_code == 400
    assert "detail" not in json.loads(response.get_body())
    assert _endpoint_of(handler)["responses"] is None


def test_adapter_accepting_malformed_bytes_does_not_document_400() -> None:
    from azure_functions_validation import PydanticAdapter

    class Lenient(PydanticAdapter):
        def parse_body(self, req: Any, model: Any) -> Any:
            return CreateUser.model_construct()

    @validate_http(body=CreateUser, adapter=Lenient())
    def handler(req: func.HttpRequest, body: CreateUser) -> Any:
        return {}

    assert _post(handler, b"{").status_code == 200
    assert _endpoint_of(handler)["responses"] is None


def test_lenient_adapter_with_fixed_409_documents_only_the_fixed_response() -> None:
    from azure_functions_validation import PydanticAdapter

    class Lenient(PydanticAdapter):
        def parse_body(self, req: Any, model: Any) -> Any:
            return CreateUser.model_construct()

    @validate_http(
        body=CreateUser,
        adapter=Lenient(),
        validation_error_response=ValidationErrorResponse(status_code=409),
    )
    def handler(req: func.HttpRequest, body: CreateUser) -> Any:
        return {}

    assert _post(handler, b"{").status_code == 200
    payload = _endpoint_of(handler)
    _validate(payload)
    assert set(payload["responses"]) == {"409"}


@pytest.mark.parametrize("custom", [False, True])
def test_fixed_409_documents_real_malformed_json_400(custom: bool) -> None:
    options: dict[str, Any] = {}
    if custom:
        options["error_formatter"] = lambda exc, status: {"custom": True}

    @validate_http(
        body=CreateUser,
        validation_error_response=ValidationErrorResponse(status_code=409),
        **options,
    )
    def handler(req: func.HttpRequest, body: CreateUser) -> Any:
        return {}

    response = _post(handler, b"{")
    assert response.status_code == 400
    payload = _endpoint_of(handler)
    _validate(payload)
    assert "409" in payload["responses"]
    documented = payload["responses"]["400"]["content"]["application/json"]["schema"]
    body = json.loads(response.get_body())
    if custom:
        assert documented == {}
    else:
        jsonschema.validate(body, documented)
        assert set(body) == set(documented["properties"])
