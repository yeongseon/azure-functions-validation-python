"""Execute the documented nested model validator with real SDK requests."""

import json
from pathlib import Path
import re
from typing import Any


def test_nested_model_validator_docs_match_http_responses() -> None:
    doc = (Path(__file__).resolve().parents[1] / "docs" / "pydantic-behavior.md").read_text(
        encoding="utf-8"
    )
    assert "## Nested model validator\n" in doc
    section = doc.split("## Nested model validator\n", 1)[1].split("\n## ", 1)[0]
    snippet = re.search(r"```python\n(.*?)```", section, re.DOTALL)
    assert snippet is not None
    outputs = re.findall(r"```json\n(.*?)```", section, re.DOTALL)
    assert len(outputs) == 2

    namespace: dict[str, Any] = {}
    exec(snippet.group(1), namespace)
    request = namespace["request"]
    valid = request({"window": {"start": 2, "end": 5}})
    invalid = request({"window": {"start": 5, "end": 2}})

    assert valid.status_code == 200
    assert json.loads(valid.get_body()) == json.loads(outputs[0]) == {"duration": 3}
    assert invalid.status_code == 422
    assert (
        json.loads(invalid.get_body())
        == json.loads(outputs[1])
        == {
            "detail": [
                {
                    "loc": ["body", "window"],
                    "msg": "Value error, end must be greater than start",
                    "type": "value_error",
                }
            ],
            "error_format_version": 1,
        }
    )
