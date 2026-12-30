"""Read local JSON Schemas and check the shape of HTTP responses."""

import json
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator
from requests import Response


@cache
def _load_schema(path: Path) -> Draft202012Validator:
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def assert_json_schema(response: Response, schema_path: Path):
    content_type = response.headers.get("Content-Type", "").split(";")[0]
    assert content_type == "application/json", "Expected an application/json response"
    body = response.json()
    error = next(_load_schema(schema_path).iter_errors(body), None)
    if error is not None:
        raise AssertionError(
            f"{schema_path.name} failed {error.validator!r} validation at {error.json_path}"
        )
    return body
