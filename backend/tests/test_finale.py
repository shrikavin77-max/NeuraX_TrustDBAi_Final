import json
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_malformed_does_not_echo_input():
    response = client.post("/api/query", json={"api_key": ["private-sentinel"]})
    assert response.status_code == 422
    assert "private-sentinel" not in response.text


def test_import_budget():
    response = client.post("/api/query/evidence/verify", json={"payload": "x"*(8*1024*1024)})
    assert response.status_code == 413 and response.json()["code"] == "TOO_LARGE"


def test_benchmark_consistency():
    root = Path(__file__).parents[2]
    cases = json.loads((root / "backend/cases-v1.json").read_text())
    artifact = json.loads((root / "frontend/evaluation.json").read_text())
    assert len(cases) == len(artifact["results"]) == len({c["id"] for c in cases})
    for case, row in zip(cases, artifact["results"]):
        assert all(row[key] == val for key, val in case.items())
    for mode, m in artifact["summary"].items():
        assert sum(m[key] for key in ("TP","TN","FP","FN","abstained")) == sum(c["error"] is not None for c in cases)
        assert m["TP"] == sum(r["error"] is True and r["decisions"][mode]=="FLAG" for r in artifact["results"])


def test_local_scripts():
    page = client.get("/").text
    assert "https://" not in page
    for name in ("react.production.min.js", "react-dom.production.min.js", "chart.umd.min.js", "utilities.css"):
        assert client.get("/static/vendor/"+name).status_code == 200
