from pathlib import Path

import yaml
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from scripts.verify_contract import compare_contracts


def test_contract_generated_matches(client: TestClient) -> None:
    expected = yaml.safe_load(
        Path("specs/002-local-accounts-authorization/contracts/openapi.yaml").read_text()
    )
    actual = client.app.openapi()  # type: ignore[union-attr]
    validate(expected)
    validate(actual)
    assert compare_contracts(expected, actual) == []
    foundation = yaml.safe_load(
        Path("specs/001-secure-application-foundation/contracts/openapi.yaml").read_text()
    )
    actual_status = {**actual, "paths": {"/api/v1/status": actual["paths"]["/api/v1/status"]}}
    assert compare_contracts(foundation, actual_status) == []


def test_missing_operation_detected() -> None:
    expected = yaml.safe_load(
        Path("specs/002-local-accounts-authorization/contracts/openapi.yaml").read_text()
    )
    actual = {**expected, "paths": {}}
    assert compare_contracts(expected, actual)


def test_extra_operation_and_changed_schema_detected(client: TestClient) -> None:
    expected = yaml.safe_load(
        Path("specs/002-local-accounts-authorization/contracts/openapi.yaml").read_text()
    )
    from copy import deepcopy

    actual = deepcopy(client.app.openapi())  # type: ignore[union-attr]
    actual["paths"]["/api/v1/status"]["post"] = actual["paths"]["/api/v1/status"]["get"]
    assert compare_contracts(expected, actual)
    actual = deepcopy(client.app.openapi())  # type: ignore[union-attr]
    actual["paths"]["/api/v1/status"]["get"]["responses"].pop("503")
    assert compare_contracts(expected, actual)


def test_export_and_verify_cli(tmp_path: Path, monkeypatch) -> None:
    import json
    import sys

    from scripts.export_openapi import main as export
    from scripts.verify_contract import main as verify

    generated = tmp_path / "contract.json"
    monkeypatch.setattr(sys, "argv", ["export", "--output", str(generated)])
    export()
    expected = "specs/002-local-accounts-authorization/contracts/openapi.yaml"
    monkeypatch.setattr(sys, "argv", ["verify", "--expected", expected, "--actual", str(generated)])
    assert verify() == 0
    document = json.loads(generated.read_text())
    document["paths"] = {}
    generated.write_text(json.dumps(document))
    assert verify() == 1
