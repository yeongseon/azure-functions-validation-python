"""Replayable ``endpoint`` metadata fixtures (v1 default, v2 opt-in).

The JSON files under ``tests/fixtures/endpoint_metadata`` are JSON-compatible
copies of ``_azure_functions_metadata``. ``source == "producer"`` fixtures are
byte-for-byte what this package emits; ``hand-authored`` fixtures cover shapes
this producer never emits (v2 response headers), absent namespaces, unknown
versions and schema-invalid payloads. A consumer can copy the directory and
replay the files without importing Validation.

After an intentional producer change, update the matching producer JSON file in
the same PR; ``test_producer_fixture_matches_current_emission`` shows the drift.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from _endpoint_fixture_producers import PRODUCERS
import azure.functions as func
from azure_functions_openapi.bridge import scan_endpoint_metadata
from azure_functions_openapi.registry import OpenAPIRegistry
from jsonschema.validators import Draft202012Validator
import pytest

from azure_functions_validation._metadata import METADATA_ATTR
from azure_functions_validation.schemas import load_endpoint_schema

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "endpoint_metadata"
FIXTURES: dict[str, dict[str, Any]] = {
    path.stem: json.loads(path.read_text(encoding="utf-8"))
    for path in sorted(FIXTURE_DIR.glob("*.json"))
}
INVALID = sorted(name for name in FIXTURES if name.startswith("invalid-"))
VALID_ENDPOINT = sorted(
    name for name in FIXTURES if "endpoint" in FIXTURES[name]["metadata"] and name not in INVALID
)


def _register(metadata: dict[str, Any]) -> dict[str, Any] | None:
    app = func.FunctionApp()

    def handler(req: func.HttpRequest) -> None:
        return None

    setattr(handler, METADATA_ATTR, metadata)
    app.route(route="fixture", methods=["POST"])(handler)
    registry = OpenAPIRegistry()
    scan_endpoint_metadata(app, registry=registry, infer_return_types=False)
    entry: dict[str, Any] | None = registry.get("post::/api/fixture")
    return entry


def test_fixture_files_are_self_describing() -> None:
    assert len(FIXTURES) == 10
    for name, doc in FIXTURES.items():
        assert doc["name"] == name
        assert doc["fixture_format"] == 1
        assert doc["source"] in {"producer", "hand-authored"}
        assert doc["description"]


@pytest.mark.parametrize("name", sorted(PRODUCERS))
def test_producer_fixture_matches_current_emission(name: str) -> None:
    emitted = getattr(PRODUCERS[name](), METADATA_ATTR)["endpoint"]

    assert FIXTURES[name]["source"] == "producer"
    assert json.loads(json.dumps(emitted)) == FIXTURES[name]["metadata"]["endpoint"]


def test_every_producer_fixture_has_a_recipe() -> None:
    producer_files = {n for n, d in FIXTURES.items() if d["source"] == "producer"}

    assert producer_files == set(PRODUCERS)


@pytest.mark.parametrize("name", VALID_ENDPOINT)
def test_valid_fixtures_satisfy_local_schema_unless_version_unknown(name: str) -> None:
    payload = FIXTURES[name]["metadata"]["endpoint"]
    errors = list(Draft202012Validator(load_endpoint_schema()).iter_errors(payload))

    assert bool(errors) == (name == "unknown-version-fallback")


@pytest.mark.parametrize("name", INVALID)
def test_invalid_fixtures_are_rejected_by_local_schema(name: str) -> None:
    payload = FIXTURES[name]["metadata"]["endpoint"]

    assert list(Draft202012Validator(load_endpoint_schema()).iter_errors(payload))


def test_consumer_replays_v1_default_path() -> None:
    entry = _register(FIXTURES["v1-body-and-response"]["metadata"])

    assert entry is not None
    assert entry["request_body"]["properties"]["name"]["type"] == "string"
    assert sorted(entry["response"]) == [200, 400, 422]
    assert "application/json" in entry["response"][200]["content"]


def test_consumer_replays_v2_media_type() -> None:
    entry = _register(FIXTURES["v2-problem-json-validation-error"]["metadata"])

    assert entry is not None
    assert "application/problem+json" in entry["response"][400]["content"]
    assert "application/json" in entry["response"][200]["content"]


def test_consumer_replays_v2_response_headers() -> None:
    entry = _register(FIXTURES["v2-response-headers"]["metadata"])

    assert entry is not None
    header = entry["response"][200]["headers"]["X-Request-Id"]
    assert header["schema"] == {"type": "string"}


def test_consumer_ignores_absent_endpoint_namespace() -> None:
    assert _register(FIXTURES["absent-endpoint-namespace"]["metadata"]) is None


def test_consumer_falls_back_without_trusting_unknown_version() -> None:
    entry = _register(FIXTURES["unknown-version-fallback"]["metadata"])

    assert entry is not None
    assert entry["response"] == {}
