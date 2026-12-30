import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

CHART = Path(__file__).resolve().parents[1] / "helm/inference"


def test_inference_contract_is_versioned_and_schema_valid():
    schema = json.loads((CHART / "inference-contract.schema.json").read_text())
    contract = json.loads((CHART / "inference-contract.json").read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(contract)

    chart = yaml.safe_load((CHART / "Chart.yaml").read_text())
    assert chart["version"] == "1.0.0"
    assert chart["annotations"][
        "codefactory.utopiklab.com/inference-contract-version"
    ] == contract["contractVersion"]
    assert contract["service"] == {
        "port": 8000,
        "basePath": "/v1",
        "healthPath": "/health",
    }
    assert contract["profiles"]["inference-p40"]["routingRoles"] == [
        "coder",
        "worker",
    ]
    assert contract["profiles"]["inference-cpu"]["routingRoles"] == ["judge"]


def test_chart_has_no_transitive_dependencies():
    lock = yaml.safe_load((CHART / ".chartlock").read_text())
    assert lock == {"schemaVersion": 1, "dependencies": []}
