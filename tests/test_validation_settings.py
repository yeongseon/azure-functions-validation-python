from __future__ import annotations

from collections.abc import Callable
import json
from typing import Any, TypeAlias

from azure.functions import HttpRequest
from pydantic import BaseModel
import pytest

from azure_functions_validation import ValidationSettings, validate_http

RequestFactory: TypeAlias = Callable[..., HttpRequest]


class Item(BaseModel):
    name: str


class Out(BaseModel):
    name: str
    note: str | None = None


def _post(factory: RequestFactory, settings: ValidationSettings, **overrides: Any) -> Any:
    @settings.validate_http(body=Item, **overrides)
    def handler(req: HttpRequest, body: Item) -> dict[str, str]:
        return {"name": body.name}

    return handler(factory(body=b'{"name":"Ada"}'))


def _out(factory: RequestFactory, settings: ValidationSettings, **overrides: Any) -> Any:
    @settings.validate_http(body=Item, response_model=Out, **overrides)
    def handler(req: HttpRequest, body: Item) -> dict[str, Any]:
        return {"name": body.name}

    return json.loads(handler(factory(body=b'{"name":"Ada"}')).get_body())


class TestSharedPolicy:
    def test_shared_value_applies_to_every_handler(
        self, mock_request_factory: RequestFactory
    ) -> None:
        shared = ValidationSettings(max_body_bytes=4)

        assert _post(mock_request_factory, shared).status_code == 413
        assert _post(mock_request_factory, shared).status_code == 413

    def test_defaults_apply_when_nothing_is_shared(
        self, mock_request_factory: RequestFactory
    ) -> None:
        assert _post(mock_request_factory, ValidationSettings()).status_code == 200

    def test_distinct_settings_keep_distinct_policies(
        self, mock_request_factory: RequestFactory
    ) -> None:
        strict = ValidationSettings(max_body_bytes=4)
        lenient = ValidationSettings(max_body_bytes=4096)

        assert _post(mock_request_factory, strict).status_code == 413
        assert _post(mock_request_factory, lenient).status_code == 200


class TestPrecedence:
    def test_endpoint_value_overrides_shared_value(
        self, mock_request_factory: RequestFactory
    ) -> None:
        shared = ValidationSettings(max_body_bytes=4)

        assert _post(mock_request_factory, shared, max_body_bytes=4096).status_code == 200

    def test_explicit_none_removes_a_shared_limit(
        self, mock_request_factory: RequestFactory
    ) -> None:
        shared = ValidationSettings(max_body_bytes=4)

        assert _post(mock_request_factory, shared, max_body_bytes=None).status_code == 200

    def test_explicit_false_overrides_a_shared_true(
        self, mock_request_factory: RequestFactory
    ) -> None:
        shared = ValidationSettings(require_json_content_type=True)
        payload = b'{"name":"Ada"}'

        @shared.validate_http(body=Item)
        def strict(req: HttpRequest, body: Item) -> dict[str, str]:
            return {"name": body.name}

        @shared.validate_http(body=Item, require_json_content_type=False)
        def relaxed(req: HttpRequest, body: Item) -> dict[str, str]:
            return {"name": body.name}

        def request() -> HttpRequest:
            return mock_request_factory(body=payload, headers={"content-type": "text/plain"})

        assert strict(request()).status_code == 415
        assert relaxed(request()).status_code == 200

    def test_response_serialization_override(self, mock_request_factory: RequestFactory) -> None:
        shared = ValidationSettings(response_exclude_none=True)

        assert _out(mock_request_factory, shared) == {"name": "Ada"}
        assert _out(mock_request_factory, shared, response_exclude_none=False) == {
            "name": "Ada",
            "note": None,
        }

    def test_shared_response_option_needs_a_response_model(self) -> None:
        shared = ValidationSettings(response_exclude_none=True)

        with pytest.raises(ValueError, match="require response_model"):
            shared.validate_http(body=Item)
        assert shared.validate_http(body=Item, response_exclude_none=False) is not None

    def test_matches_a_direct_validate_http_call(
        self, mock_request_factory: RequestFactory
    ) -> None:
        @validate_http(body=Item, max_body_bytes=4)
        def direct(req: HttpRequest, body: Item) -> dict[str, str]:
            return {"name": body.name}

        shared = _post(mock_request_factory, ValidationSettings(max_body_bytes=4))
        expected = direct(mock_request_factory(body=b'{"name":"Ada"}'))

        assert shared.status_code == expected.status_code
        assert shared.get_body() == expected.get_body()


class TestSettingsObject:
    def test_rejects_per_endpoint_models(self) -> None:
        with pytest.raises(TypeError, match="belong on validate_http"):
            ValidationSettings(body=Item)  # type: ignore[call-arg]

    def test_rejects_unknown_options(self) -> None:
        with pytest.raises(TypeError, match="unsupported option"):
            ValidationSettings(max_body_byte=1)  # type: ignore[call-arg]

    def test_is_immutable_and_exposes_read_only_options(self) -> None:
        shared = ValidationSettings(status_code=201)

        with pytest.raises(AttributeError):
            shared.status_code = 200
        with pytest.raises(TypeError):
            shared.options["status_code"] = 200  # type: ignore[index]
        assert dict(shared.options) == {"status_code": 201}

    def test_with_options_returns_a_new_object(self) -> None:
        base = ValidationSettings(max_body_bytes=4, status_code=201)
        derived = base.with_options(max_body_bytes=None)

        assert dict(base.options) == {"max_body_bytes": 4, "status_code": 201}
        assert dict(derived.options) == {"max_body_bytes": None, "status_code": 201}

    def test_invalid_shared_value_surfaces_when_a_handler_is_decorated(self) -> None:
        shared = ValidationSettings(max_body_bytes=0)

        with pytest.raises(ValueError, match="max_body_bytes"):
            shared.validate_http(body=Item)

    def test_repr_lists_configured_options(self) -> None:
        assert repr(ValidationSettings(max_body_bytes=4)) == "ValidationSettings(max_body_bytes=4)"
