import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.api import routes_database
from app.config import settings
from app.core.answer_verifier import AnswerVerifier
from app.core.database_manager import db_manager
from app.core.query_validator import QueryValidator
from app.main import app
from app.sample_data import init_databases


client = TestClient(app)


@pytest.mark.parametrize("subject,field,actual,other", [
    ("Divya", "attendance_percentage", 84, 96),
    ("North", "revenue", 30, 70),
    ("Mira", "balance", 400, 800),
])
def test_verdict_chain(subject, field, actual, other):
    sql = (f"SELECT '{subject}' AS name, {actual} AS {field}, {other} AS points "
           f"UNION ALL SELECT 'Second', {other}, 1")
    label = field.split("_")[0]
    response = client.post("/api/query", json={
        "database_id": "college_records", "question": f"Show {label}",
        "custom_sql": sql, "simulate_answer": f"{subject} has {other} {label}."
    })
    assert response.status_code == 200
    data = response.json()
    verification = data["verification"]
    assert verification["status"] == "UNVERIFIED"
    assert not verification["grounded"]
    assert data["claims"][0]["verdict"] == "CONTRADICTED"
    assert data["claims"][0]["database_value"] == actual
    assert verification["reason"] == data["claims"][0]["reason"]
    history = client.get("/api/history").json()[0]
    assert history["verification_status"] == verification["status"]
    assert history["reliability_score"] == verification["reliability_score"]


@pytest.mark.parametrize("answer", ["Mira has 50 points.", "Unknown has 50 points.",
                                    "Mira has 50 medals."])
def test_missing_or_ambiguous(answer):
    rows = [{"name": "Mira", "points": n} for n in (50, 70)]
    result = AnswerVerifier.verify_answer("", "", list(rows[0]), rows, 2, answer)
    assert not result["grounded"]
    assert result["claims_breakdown"][0]["status"] == "UNVERIFIED"


def test_auditor_failure(monkeypatch):
    monkeypatch.setattr(AnswerVerifier, "_semantic_verify_llm", lambda **kwargs: None)
    result = AnswerVerifier.verify_answer("", "", ["name", "points"],
        [{"name": "Mira", "points": 5}], 1, "Mira has 9 points.", provider="gemini", api_key="test")
    assert result["checks"]["semantic_verification"]["status"] == "UNAVAILABLE"
    assert result["status"] == "UNVERIFIED"


@pytest.mark.parametrize("sql", [
    "SELECT * FROM sqlite_schema", "SELECT * FROM pragma_table_info('students')",
    "SELECT load_extension('x')", "SELECT * FROM unknown_table",
    "SELECT * FROM students UNION SELECT * FROM sqlite_master",
    "WITH a AS (SELECT * FROM missing) SELECT * FROM a",
])
def test_sql_policy(sql):
    assert not QueryValidator.sanitize_and_validate(sql, tables=["students"])[0]


def test_nested_limit_and_join(monkeypatch):
    monkeypatch.setattr(settings, "max_query_rows", 3)
    result = db_manager.execute_query("college_records", """
        WITH a AS (SELECT name FROM students LIMIT 5)
        SELECT a.name FROM a JOIN (SELECT name FROM students) b ON a.name=b.name
        UNION ALL SELECT name FROM students LIMIT 900""")
    assert result["row_count"] == 3
    assert result["query"].endswith("LIMIT 3")


def test_deadline(monkeypatch):
    monkeypatch.setattr(settings, "query_timeout_seconds", 0.01)
    response = client.post("/api/query", json={"question": "count", "database_id": "college_records",
        "custom_sql": "SELECT COUNT(*) FROM students a, students b, students c, students d, students e, students f, students g"})
    assert response.status_code == 408
    assert response.json()["code"] == "QUERY_TIMEOUT"


def test_upload_boundaries(monkeypatch, tmp_path):
    monkeypatch.setattr(routes_database, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(routes_database, "MAX_CSV_BYTES", 4)
    for filename, code in [("../bad.csv", 400), ("bad:stream.csv", 400), ("large.csv", 413)]:
        response = client.post("/api/databases/upload-csv", files={"file": (filename, b"a,b\n1,2")})
        assert response.status_code == code
    assert not list(tmp_path.iterdir())
    for options in [{"file_path": "../other.db"}, {"uri": "sqlite:///other.db"}]:
        response = client.post("/api/databases/connect", json={"name": "outside", "db_type": "sqlite", **options})
        assert response.status_code == 400


def test_fresh_start(tmp_path, monkeypatch):
    monkeypatch.setattr(init_databases, "BASE_DIR", str(tmp_path))
    init_databases.init_all()
    files = list(tmp_path.glob("*.db"))
    assert len(files) == 5
    with sqlite3.connect(files[0]) as db:
        db.execute("CREATE TABLE preserved(value TEXT)")
    before = {f: f.read_bytes() for f in files}
    init_databases.init_all()
    assert before == {f: f.read_bytes() for f in files}


def test_startup_and_all_databases():
    with TestClient(app) as live:
        assert live.get("/health").json()["status"] == "healthy"
        for db in ("college_records", "ecommerce_store", "healthcare", "hospital_records", "banking_finance"):
            table = live.get(f"/api/databases/{db}/schema").json()["tables"][0]["name"]
            response = live.post("/api/query", json={"question": "Show records", "database_id": db,
                "custom_sql": f'SELECT * FROM "{table}" LIMIT 2', "provider": "offline"})
            assert response.status_code == 200 and response.json()["row_count"] == 2


def test_unsupported_consistency():
    data = client.post("/api/query", json={"database_id": "college_records",
        "question": "Compose an emotional sonnet about the rainy monsoon season in Paris"}).json()
    history = client.get("/api/history").json()[0]
    score = data["verification"]["reliability_score"]
    assert history["reliability_score"] == score
    assert f"{score}/100" in next(step["description"] for step in data["trust_pipeline"] if step["name"] == "Hallucination Checked")
    assert data["security"]["status"] == "SKIPPED"
    assert data["security"]["rules_checked"] == []


def test_cors_history():
    headers = {"Origin": "http://localhost:5173", "Access-Control-Request-Method": "DELETE"}
    assert client.options("/api/history", headers=headers).status_code == 200
    headers["Origin"] = "https://untrusted.invalid"
    assert client.options("/api/history", headers=headers).status_code == 400
