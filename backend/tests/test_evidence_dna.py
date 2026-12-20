import base64
import json
from pathlib import Path
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.main import app
from app.core.evidence_dna import STAGES, digest, verify, public_info, source_columns

client = TestClient(app)


def query(**params):
    data = dict(
        database_id="college_records",
        question="Who has the highest attendance?",
        provider="offline",
    )
    res = client.post("/api/query", json=data | params)
    assert res.status_code == 200, res.text
    return res.json()


def parts(result):
    body = json.loads(result["evidence_dna"]["payload"])
    return {s["stage"]: s["data"] for s in body["chain"]}


@pytest.fixture(scope="module")
def example():
    return query()


def test_links_and_history():
    result = query()
    data = parts(result)
    receipt = result["evidence_dna"]
    body = json.loads(receipt["payload"])
    key = client.get("/api/query/evidence/key").json()
    Ed25519PublicKey.from_public_bytes(base64.b64decode(key["public_key"])).verify(
        base64.b64decode(receipt["signature"]), receipt["payload"].encode()
    )
    assert list(data) == list(STAGES)
    assert data["execution"]["rows"] == result["rows"]
    assert data["execution"]["row_hashes"] == list(map(digest, result["rows"]))
    assert data["decision"]["legacy_sha256"] == result["receipt_hash"]
    assert data["claims"] == result["claims"]
    cells = data["claims"][0]["cells"]
    assert {(c["row"], c["column"]) for c in cells} == {
        (0, "name"),
        (0, "attendance_percentage"),
    }
    sources = {s["column"]: s["sources"] for s in data["execution"]["column_lineage"]}
    assert sources["name"] == ["students.name"]
    assert sources["attendance_percentage"] == ["attendance.attendance_percentage"]
    history = client.get("/api/history").json()[0]
    assert history["evidence_root"] == body["root"]
    assert history["receipt_id"] == body["header"]["receipt_id"]
    assert client.post("/api/query/evidence/verify", json=receipt).json()["valid"]


@pytest.mark.parametrize("stage", STAGES)
def test_changed_stage(example, stage):
    receipt = example["evidence_dna"].copy()
    body = json.loads(receipt["payload"])
    body["chain"][STAGES.index(stage)]["data"] = "changed"
    receipt["payload"] = json.dumps(body)
    result = client.post("/api/query/evidence/verify", json=receipt).json()
    assert not result["valid"] and result["stage"] == stage


def test_bad_signature_and_untrusted_key(example):
    receipt = example["evidence_dna"]
    assert (
        verify(receipt | {"signature": "AAAA"}, public_info()["public_key"])["status"]
        == "INVALID_SIGNATURE"
    )
    assert verify(receipt, base64.b64encode(bytes(32)))["status"] == "UNKNOWN_KEY"
    assert not verify(receipt | {"additional": True}, public_info()["public_key"])[
        "valid"
    ]
    assert not verify({}, public_info()["public_key"])["valid"]


def test_repair_and_scalar():
    result = query(
        question="Average price of products",
        database_id="ecommerce_store",
        custom_sql="SELECT ROUND(AVG(price),0) FROM products",
        autoheal=True,
    )
    stages = parts(result)
    assert stages["original_audit"]["counterfactual"]["status"] == "COUNTEREXAMPLE"
    assert stages["repair"]["repair_status"] == "REPAIRED"
    assert stages["final_audit"]["counterfactual"]["executed"] == 5
    assert stages["execution"]["sql"] == result["final_sql"]
    assert stages["execution"]["column_lineage"][0]["sources"] == ["products.price"]
    assert stages["claims"][0]["cells"] == [{"row": 0, "column": "AVG(price)"}]


def test_authentic_contradiction():
    result = query(
        question="Show student attendance",
        custom_sql="SELECT 'Arun' name,96 attendance_percentage UNION ALL SELECT 'Divya',84",
        simulate_answer="Divya has 96% attendance.",
    )
    stages = parts(result)
    assert stages["answer"]["origin"] == "supplied"
    assert stages["claims"][0]["verdict"] == "CONTRADICTED"
    assert {cell["row"] for cell in stages["claims"][0]["cells"]} == {1}
    checked = verify(result["evidence_dna"], public_info()["public_key"])
    assert checked["valid"] and checked["answer_status"] == "UNVERIFIED"


def test_withheld_and_unsupported():
    for result in [
        query(
            question="Show orders",
            database_id="ecommerce_store",
            custom_sql="SELECT * FROM orders WHERE status='Pending'",
            autoheal=True,
        ),
        query(
            question="Compose an emotional sonnet about the rainy monsoon season in Paris"
        ),
    ]:
        data = parts(result)
        assert data["execution"]["status"] == "SKIPPED"
        assert data["execution"]["sql"] is None and not data["claims"]
        assert data["answer"]["origin"] == "system_explanation"


def test_no_connection_or_request_secrets():
    result = query(api_key="do-not-record-this-marker")
    payload = result["evidence_dna"]["payload"]
    assert "do-not-record-this-marker" not in payload
    assert "sqlite:///" not in payload and "sample_rows" not in payload


def test_offline_cli(example, tmp_path):
    key = tmp_path / "key.json"
    key.write_text(json.dumps(public_info()))
    path = tmp_path / "receipt.json"
    path.write_text(json.dumps(example["evidence_dna"]))
    script = Path(__file__).parents[1] / "app/core/evidence_dna.py"
    result = subprocess.run(
        [sys.executable, str(script), str(path), "--key", str(key)],
        capture_output=True,
        check=True,
    )
    assert json.loads(result.stdout)["valid"]


def test_cte_alias():
    schema = [dict(name="sales", columns=[dict(name="amount")])]
    items = source_columns(
        "WITH x AS (SELECT amount AS cost FROM sales) SELECT SUM(cost) AS total FROM x",
        ["total"],
        schema,
    )
    assert items[0]["sources"] == ["sales.amount"]


def test_projected_keys_only():
    sql = "SELECT student_id AS id, name FROM students ORDER BY student_id LIMIT 2"
    run = parts(query(question="Show students", custom_sql=sql))["execution"]
    assert run["projected_keys"] == [
        {"students": {"student_id": r["id"]}} for r in run["rows"]
    ]
    assert parts(query())["execution"]["projected_keys"] == [{}]


def test_row_count_and_empty_result():
    empty = parts(query(question="Show students with attendance above 100%."))
    assert (
        not empty["execution"]["rows"] and empty["claims"][0]["scope"] == "result_set"
    )
    assert empty["claims"][0]["cells"] == []
    many = parts(query(question="List all students"))
    assert any(c["scope"] == "result_set" for c in many["claims"])


def test_each_issue_has_independent_identity(example):
    other = query()
    assert (
        parts(other)["execution"]["row_hashes"]
        == parts(example)["execution"]["row_hashes"]
    )
    for field in ("root", "header"):
        assert (
            json.loads(other["evidence_dna"]["payload"])[field]
            != json.loads(example["evidence_dna"]["payload"])[field]
        )


def test_configured_key_survives_process_restart():
    import os

    env = dict(os.environ, NEURAX_RECEIPT_KEY=base64.b64encode(os.urandom(32)).decode())
    script = (
        "from app.core.evidence_dna import public_info; print(public_info()['key_id'])"
    )
    keys = [
        subprocess.check_output(
            [sys.executable, "-c", script], cwd=Path(__file__).parents[1], env=env
        )
        for _ in range(2)
    ]
    assert keys[0] == keys[1]


def test_department_source_snapshot():
    import sqlite3
    from app.config import SAMPLE_DATA_DIR
    result = query(question="How many students are in the AI department?")
    run = parts(result)["execution"]
    aggregate = run["aggregate"]
    with sqlite3.connect((SAMPLE_DATA_DIR / "college_records.db").as_uri()+"?mode=ro", uri=True) as db:
        expected = db.execute("""SELECT student_id FROM students WHERE dept_id IN
            (SELECT dept_id FROM departments WHERE dept_name LIKE 'Artificial Intelligence%')""").fetchall()
    assert len(expected) == run["rows"][0]["student_count"] == 5
    assert sorted(x[0] for x in expected) == sorted(r["s.student_id"] for r in aggregate["records"])
    assert all(set(r) == {"s.student_id", "d.dept_name"} for r in aggregate["records"])
    assert aggregate["filters"] and "JOIN" in aggregate["source_sql"]
    assert verify(result["evidence_dna"], public_info()["public_key"])["valid"]


@pytest.mark.parametrize("question,operation,key", [
    ("Average price of products.", "AVG", "price"),
    ("Total revenue from orders", "SUM", "total_amount"),
])
def test_numeric_contributions(question, operation, key):
    result = query(database_id="ecommerce_store", question=question)
    stages = parts(result)
    assert stages["request"]["database_id"] == "ecommerce_store"
    evidence = stages["execution"]["aggregate"]
    values = [r[key] for r in evidence["records"]]
    calc = next(c for c in evidence["calculations"] if c["operation"] == operation)
    assert calc["total"] == pytest.approx(sum(values))
    assert calc["count"] == len(values)
    expected = sum(values) / len(values) if operation == "AVG" else sum(values)
    assert result["rows"][0][calc["column"]] == pytest.approx(expected)


def test_attribution_limits(monkeypatch):
    from app.core.database_manager import db_manager, settings
    run = db_manager.execute_query
    for sql in ("SELECT COUNT(DISTINCT email) FROM students",
                "SELECT AVG(cgpa) FROM students GROUP BY dept_id"):
        assert run("college_records", sql)["aggregate"]["records"] is None
    monkeypatch.setattr(settings, "max_query_rows", 2)
    assert run("college_records", "SELECT COUNT(*) FROM students")["aggregate"]["records"] is None


def test_empty_score_explanation_and_switch():
    top = query()
    assert "Arun" in str(top["rows"])
    empty = query(question="Show students with attendance above 100%.")
    assert parts(empty)["execution"]["rows"] == []
    import sqlite3
    from app.config import SAMPLE_DATA_DIR
    with sqlite3.connect((SAMPLE_DATA_DIR / "college_records.db").as_uri()+"?mode=ro", uri=True) as db:
        assert db.execute(empty["sanitized_sql"]).fetchall() == []
        assert db.execute("SELECT MAX(attendance_percentage) FROM attendance").fetchone() == (96,)
    assert "> 100" in empty["sanitized_sql"]
    assert empty["verification"]["reliability_score"] == 96
    assert "four points" in empty["verification"]["reason"]
