import json
import subprocess
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
CHART = ROOT / "helm/inference"
WORKFLOW = ROOT / ".github/workflows/ci.yml"


def functional_values():
    values = yaml.safe_load((CHART / "values.yaml").read_text())
    values["inference"]["servers"] = [
        {
            "name": "inference-p40",
            "replicas": 1,
            "modelDir": "/models",
            "modelArgs": ["--model", "/models/coder.gguf"],
            "serverArgs": [],
            "nodeSelector": {"accelerator.example.test/class": "gpu"},
            "service": {"port": 8000},
            "resources": {
                "requests": {"cpu": "1", "memory": "2Gi", "nvidia.com/gpu": 1},
                "limits": {"cpu": "2", "memory": "4Gi", "nvidia.com/gpu": 1},
            },
        },
        {
            "name": "inference-cpu",
            "replicas": 1,
            "modelDir": "/models",
            "modelArgs": ["--model", "/models/judge.gguf"],
            "serverArgs": [],
            "service": {"port": 8000},
            "resources": {
                "requests": {"cpu": "1", "memory": "2Gi"},
                "limits": {"cpu": "2", "memory": "4Gi"},
            },
        },
    ]
    values["inference"]["ingress"] = {
        "enabled": True,
        "className": "traefik",
        "annotations": {},
        "routes": [
            {
                "host": "inference.example.test",
                "path": "/v1",
                "pathType": "Prefix",
                "profile": "inference-p40",
            },
            {
                "host": "inference.example.test",
                "path": "/judge/v1",
                "pathType": "Prefix",
                "profile": "inference-cpu",
            },
        ],
        "tls": [{
            "hosts": ["inference.example.test"],
            "secretName": "inference-functional-tls",
        }],
        "certManager": {"enabled": False, "issuerName": "", "issuerKind": "ClusterIssuer"},
    }
    return values


def render(values, *, check=True):
    serialized = yaml.safe_dump(values)
    lint = subprocess.run(
        ["helm", "lint", "--strict", str(CHART), "--values", "-"],
        input=serialized, text=True, capture_output=True, check=False,
    )
    if lint.returncode:
        return lint
    return subprocess.run(
        [
            "helm", "template", "inference", str(CHART),
            "--namespace", "inference", "--values", "-",
        ],
        input=serialized, text=True, capture_output=True, check=check,
    )


def test_inference_request_path_tls_and_release_readiness():
    values = functional_values()
    rendered = render(values)
    resources = [item for item in yaml.safe_load_all(rendered.stdout) if item]
    deployments = {
        item["metadata"]["name"]: item
        for item in resources if item["kind"] == "Deployment"
    }
    services = {
        item["metadata"]["name"]: item
        for item in resources if item["kind"] == "Service"
    }
    for profile in ("inference-p40", "inference-cpu"):
        container = deployments[profile]["spec"]["template"]["spec"]["containers"][0]
        assert container["readinessProbe"]["httpGet"] == {
            "path": "/health",
            "port": "http",
        }
        assert container["ports"][0]["containerPort"] == 8000
        assert services[profile]["spec"]["ports"][0] == {
            "name": "http",
            "protocol": "TCP",
            "port": 8000,
            "targetPort": "http",
        }

    ingress = next(item for item in resources if item["kind"] == "Ingress")
    assert ingress["spec"]["tls"] == values["inference"]["ingress"]["tls"]
    assert {
        (path["path"], path["backend"]["service"]["name"], path["backend"]["service"]["port"]["number"])
        for path in ingress["spec"]["rules"][0]["http"]["paths"]
    } == {
        ("/v1", "inference-p40", 8000),
        ("/judge/v1", "inference-cpu", 8000),
    }


def test_versioned_contract_matches_schema_and_chart_metadata():
    schema = json.loads((CHART / "inference-contract.schema.json").read_text())
    contract = json.loads((CHART / "inference-contract.json").read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(contract)
    chart = yaml.safe_load((CHART / "Chart.yaml").read_text())

    assert chart["version"] == contract["contractVersion"]
    assert chart["annotations"][
        "codefactory.utopiklab.com/inference-contract-version"
    ] == contract["contractVersion"]
    assert contract["service"] == {
        "port": 8000,
        "basePath": "/v1",
        "healthPath": "/health",
    }
    assert contract["profiles"]["inference-p40"]["routingRoles"] == ["coder", "worker"]
    assert contract["profiles"]["inference-cpu"]["routingRoles"] == ["judge"]


def test_chart_rejects_an_ambiguous_duplicate_profile():
    values = functional_values()
    values["inference"]["servers"].append(
        dict(values["inference"]["servers"][0]))
    result = render(values, check=False)

    assert result.returncode != 0
    assert "profile names must be unique" in result.stderr


def test_publication_requires_validation_and_verifies_immutable_source():
    workflow = yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)
    publish = workflow["jobs"]["publish-chart"]
    script = next(
        step["run"] for step in publish["steps"]
        if step.get("name") == "Package and publish chart"
    )

    assert publish["needs"] == ["functional"]
    condition = " ".join(publish["if"].split())
    assert "success()" in condition
    assert "vars.HELM_CHART_PUBLISH_ENABLED == 'true'" in condition
    assert "Refusing to overwrite existing released chart version" in script
    assert 'source_version="0.0.0-sha.${GITHUB_SHA}"' in next(
        step["run"] for step in publish["steps"]
        if step.get("id") == "chart-version"
    )
    assert "oras resolve" in script
    assert "source_revision" in script
