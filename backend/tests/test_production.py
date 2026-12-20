"""Deployment and persistent identity integration checks."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

BACKEND = Path(__file__).resolve().parents[1]
ISSUE = """
from fastapi.testclient import TestClient
from app.main import app
with TestClient(app) as client:
    result = client.post("/api/query", json={
        "question": "Who has the highest attendance?",
        "database_id": "college_records",
        "provider": "offline",
    })
    result.raise_for_status()
    print(json.dumps({
        "key": client.get("/api/query/evidence/key").json(),
        "receipt": result.json()["evidence_dna"],
    }))
"""
CHECK = """
from fastapi.testclient import TestClient
from app.main import app
with TestClient(app) as client:
    original = json.loads(sys.stdin.read())
    assert original["key"] == client.get("/api/query/evidence/key").json()
    receipt = original["receipt"]
    def valid(value):
        return client.post("/api/query/evidence/verify", json=value).json()["valid"]
    assert valid(receipt)
    tampered = dict(receipt, payload=receipt["payload"] + " ")
    assert not valid(tampered)
    assert valid(receipt)
    print(json.dumps(original["key"]["key_id"]))
"""


def run(code, env, data=None):
    return subprocess.run(
        [sys.executable, "-c", "import json, sys\n" + code],
        cwd=BACKEND, env=env, input=data, text=True,
        capture_output=True, check=True, timeout=60,
    ).stdout.splitlines()[-1]


def test_receipt_across_restarts_and_concurrent_initialization(tmp_path):
    env = dict(os.environ, NEURAX_KEY_DIR=str(tmp_path / "private"))
    for name in ("NEURAX_RECEIPT_KEY", "NEURAX_PUBLIC_DEMO"):
        env.pop(name, None)
    db = BACKEND / "app/sample_data/college_records.db"
    before = hashlib.sha256(db.read_bytes()).digest()
    command = [sys.executable, "-c",
        "from app.core.evidence_dna import public_info; print(public_info()['key_id'])"]
    processes = [
        subprocess.Popen(command, cwd=BACKEND, env=env, stdout=subprocess.PIPE, text=True)
        for _ in range(4)
    ]
    keys = []
    for process in processes:
        keys.append(process.communicate(timeout=30)[0].strip())
        assert process.returncode == 0
    data = run(ISSUE, env)
    assert keys == [json.loads(run(CHECK, env, data))] * 4
    assert hashlib.sha256(db.read_bytes()).digest() == before
    key = tmp_path / "private/receipt.ed25519"
    key.write_bytes(b"broken")
    broken = subprocess.run(command, cwd=BACKEND, env=env, capture_output=True)
    assert broken.returncode and key.read_bytes() == b"broken"


def test_public_demo_isolated():
    env = dict(os.environ, NEURAX_PUBLIC_DEMO="1",
               NEURAX_RECEIPT_KEY=base64.b64encode(os.urandom(32)).decode())
    assert run("""
from fastapi.testclient import TestClient
from app.main import app
from app.core.database_manager import db_manager
import sqlite3
with TestClient(app) as client:
    assert client.get("/health").json()["status"] == "healthy"
    assert client.get("/").status_code == 200
    assert client.get("/static/vendor/icons.svg").status_code == 200
    ids = {entry["id"] for entry in client.get("/api/databases").json()}
    assert ids == {"college_records", "ecommerce_store", "healthcare", "hospital_records",
                   "banking_finance", "demo_sections"}
    for db in db_manager.databases.values():
        with sqlite3.connect(db["file_path"]) as connection:
            assert connection.execute("pragma integrity_check").fetchone() == ("ok",)
            assert not connection.execute("pragma foreign_key_check").fetchall()
    with sqlite3.connect(db_manager.databases["college_records"]["file_path"]) as connection:
        assert connection.execute("select tutor_name from sections where section = 'A'").fetchone() == ("Tutor A",)
        assert connection.execute("select email from students where student_id = 101").fetchone() == ("student101@example.invalid",)
    for path in ("/api/databases/connect", "/api/databases/upload-csv", "/api/settings"):
        assert client.post(path, json={}).status_code == 404
    response = client.post("/api/query", json={"database_id": "demo_sections",
                   "question": "Count demo_sections?", "provider": "ollama"})
    response.raise_for_status()
    assert response.json()["rows"] == [{"COUNT(*)": 3}]
    assert response.json()["provider_used"] == "offline_heuristic_engine"
    assert client.get("/api/history").json() == []
    assert client.delete("/api/history").status_code == 404
    assert client.post("/api/hallucination/test-candidate", content="x" * 131073).status_code == 413
    print("isolated")
""", env) == "isolated"
