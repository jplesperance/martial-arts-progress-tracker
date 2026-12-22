"""Verify material operations, response schemas and headers against OpenAPI."""

import argparse
import json
from pathlib import Path
from typing import Any

import yaml
from openapi_spec_validator import validate


def _resolve(document: dict[str, Any], value: Any) -> Any:
    if isinstance(value, list):
        return [_resolve(document, item) for item in value]
    if not isinstance(value, dict):
        return value
    if "$ref" in value:
        pointer = value["$ref"]
        if not pointer.startswith("#/"):
            raise ValueError("external schema references unsupported")
        target: Any = document
        for key in pointer[2:].split("/"):
            target = target[key.replace("~1", "/").replace("~0", "~")]
        return _resolve(document, target)
    return {
        key: _resolve(document, item)
        for key, item in value.items()
        if key not in {"title", "description", "summary", "examples"}
    }


def _operations(document: dict[str, Any]) -> dict[str, Any]:
    result = {}
    for path, methods in document["paths"].items():
        for method, operation in methods.items():
            if method not in {"get", "head", "post", "put", "patch", "delete", "options", "trace"}:
                continue
            operation = _resolve(document, operation)
            operation.setdefault("security", [])
            result[f"{method} {path}"] = operation
    return result


def compare_contracts(expected: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    wanted, got = _operations(expected), _operations(actual)
    return [
        name for name in sorted(wanted.keys() | got.keys()) if wanted.get(name) != got.get(name)
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", required=True, type=Path)
    parser.add_argument("--actual", required=True, type=Path)
    args = parser.parse_args()
    expected = yaml.safe_load(args.expected.read_text(encoding="utf-8"))
    actual = json.loads(args.actual.read_text(encoding="utf-8"))
    validate(expected)
    validate(actual)
    findings = compare_contracts(expected, actual)
    if findings:
        print("Contract drift: " + ", ".join(findings))
        return 1
    print("Contract verification passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
