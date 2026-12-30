import json
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CHART = ROOT / "helm/inference"


def test_inference_request_path_tls_and_release_readiness():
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
    serialized = yaml.safe_dump(values)
    lint = subprocess.run(
        ["helm", "lint", "--strict", str(CHART), "--values", "-"],
        input=serialized, text=True, capture_output=True, check=False,
    )
    assert lint.returncode == 0, lint.stderr
    rendered = subprocess.run(
        [
            "helm", "template", "inference", str(CHART),
            "--namespace", "inference", "--values", "-",
        ],
        input=serialized, text=True, capture_output=True, check=True,
    )
    resources = [item for item in yaml.safe_load_all(rendered.stdout) if item]
    deployments = {
        item["metadata"]["name"]: item
        for item in resources if item["kind"] == "Deployment"
    }
    services = {
        item["metadata"]["name"]: item
        for item in resources if item["kind"] == "Service"
    }
    contract = json.loads((CHART / "inference-contract.json").read_text())
    assert contract["service"] == {
        "port": 8000,
        "basePath": "/v1",
        "healthPath": "/health",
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
