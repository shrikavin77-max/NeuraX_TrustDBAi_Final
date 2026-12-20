from pathlib import Path
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core import sql_healer
from app.core.database_manager import db_manager
from app.core.intent_contract import extract_contract
from app.core.sql_auditor import audit_sql
from app.core.query_validator import QueryValidator
from app.core.counterfactual import counterfactual
from app.config import settings

client = TestClient(app)
AVG = "Average price of products"
ROUND = "SELECT ROUND(AVG(price),0) FROM products"
SHOP = "ecommerce_store"


def request(q, sql, db=SHOP, path="/api/query/semantic-audit"):
    response = client.post(
        path,
        json=dict(
            question=q,
            custom_sql=sql,
            autoheal=True,
            provider="offline",
            database_id=db,
        ),
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize(
    "q,sql",
    [
        (AVG, ROUND),
        (AVG, "SELECT SUM(price) FROM products"),
        ("Show completed orders", "SELECT * FROM orders"),
        ("Show completed orders", "SELECT * FROM orders WHERE status='Pending'"),
        (
            "Show products with price above 10",
            "SELECT name FROM products WHERE price>=10",
        ),
        (
            "Show products with price above 10",
            "SELECT name FROM products WHERE price>9",
        ),
        (
            "Top 3 products by price",
            "SELECT name,price FROM products ORDER BY price ASC LIMIT 3",
        ),
        (
            "Top 3 products by price",
            "SELECT name,price FROM products ORDER BY price DESC LIMIT 2",
        ),
        ("Show distinct customer city", "SELECT city FROM customers"),
        ("Show customer city", "SELECT DISTINCT city FROM customers"),
        ("Count orders by status", "SELECT count(*) FROM orders"),
        (
            "Count orders by status",
            "SELECT payment_method,count(*) FROM orders GROUP BY payment_method",
        ),
        (
            "Show orders from 2026-01-01 to 2026-01-10",
            "SELECT * FROM orders WHERE order_date BETWEEN '2026-01-01' AND '2026-01-11'",
        ),
        (
            "Show customer names and orders",
            "SELECT c.name,o.order_id FROM customers c JOIN orders o ON o.order_id=c.customer_id",
        ),
        (
            "Show orders where status is Completed and total amount above 100",
            "SELECT * FROM orders WHERE status='Completed'",
        ),
    ],
)
def test_verified_repairs(q, sql):
    data = request(q, sql)
    assert data["repair_status"] == "REPAIRED", (
        data["repair_reason"],
        data["repair_trace"][-1]["proposed_sql"] if data["repair_trace"] else None,
    )
    assert data["original_sql"] == sql and data["final_sql"] != sql
    assert data["semantic_verdict"] == "ALIGNED"
    last = data["repair_trace"][-1]
    assert last["security"] == "PASSED" and last["accepted"]
    assert last["counterfactual"]["executed"] == 5
    assert all(t["status"] == "PASS" for t in last["counterfactual"]["tests"])
    if data["original_counterfactual"]["status"] == "COUNTEREXAMPLE":
        assert last["resolved"] is True


def test_source_and_history(monkeypatch):
    source = Path(db_manager.databases[SHOP]["file_path"])
    before = source.read_bytes()
    calls = []
    execute = db_manager.execute_query

    def record(db, sql):
        calls.append(sql)
        return execute(db, sql)

    monkeypatch.setattr(db_manager, "execute_query", record)
    data = request(AVG, ROUND, path="/api/query")
    assert data["original_semantic_audit"]["verdict"] == "ALIGNED"
    assert data["original_counterfactual"]["tests"][0]["witness"]["expected"] == [6.625]
    assert calls == [data["final_sql"]] and "ROUND" not in calls[0]
    assert data["rows"] and data["claims"]
    assert (
        data["verification"]["grounded"] and data["claims"][0]["verdict"] == "SUPPORTED"
    )
    history = client.get("/api/history").json()[0]
    for field in (
        "repair_status",
        "repair_trace",
        "original_sql",
        "final_sql",
        "original_counterfactual",
    ):
        assert history[field] == data[field]
    assert source.read_bytes() == before


@pytest.mark.parametrize(
    "q,sql,status",
    [
        (AVG, "SELECT AVG(price) FROM products", "NOT_REQUIRED"),
        ("Show recent orders", "SELECT * FROM orders", "CLARIFICATION_REQUIRED"),
        (
            "Show orders",
            "SELECT * FROM orders UNION SELECT * FROM orders",
            "UNSUPPORTED",
        ),
        ("Show orders", "SELECT * FROM orders WHERE status='Pending'", "UNSUPPORTED"),
        ("Average price of products rounded to nearest integer", ROUND, "UNSUPPORTED"),
    ],
)
def test_abstention(q, sql, status):
    result = request(q, sql)
    assert result["repair_status"] == status and result["repair_trace"] == []
    assert result["original_sql"] == sql


def test_blocked():
    assert (
        client.post(
            "/api/query/semantic-audit",
            json=dict(
                database_id=SHOP,
                question=AVG,
                custom_sql="DELETE FROM products",
                autoheal=True,
            ),
        ).status_code
        == 403
    )


def test_immutable():
    schema = db_manager.introspect_schema(SHOP)
    c = extract_contract(AVG, schema)
    before = deepcopy(c)
    security = QueryValidator.sanitize_and_validate(ROUND)
    audit = audit_sql(c, security[1], schema)
    challenge = counterfactual.evaluate(c, security[1], audit, schema)
    assert (
        sql_healer.heal(AVG, c, schema, ROUND, security, audit, challenge).repair_status
        == "REPAIRED"
    )
    assert c == before


def test_timeout(monkeypatch):
    monkeypatch.setattr(settings, "repair_timeout_seconds", 0)
    assert request(AVG, ROUND)["repair_status"] == "TIMEOUT"


@pytest.mark.parametrize(
    "proposal,status",
    [(ROUND, "Repeated"), ("DELETE FROM products", "Security Violation")],
)
def test_bad_proposal(monkeypatch, proposal, status):
    monkeypatch.setattr(sql_healer, "propose", lambda *args: (proposal, []))
    data = request(AVG, ROUND, path="/api/query")
    assert data["repair_attempts"] == 1 and status in data["repair_reason"]
    assert data["repair_status"] == "REPAIR_FAILED" and not data["rows"]
    assert not data["verification"]["grounded"]


def test_new_discrepancy_rejected(monkeypatch):
    # Matches the first four worlds, loses precision on the fractional holdout.
    monkeypatch.setattr(settings, "repair_attempts", 1)
    monkeypatch.setattr(
        sql_healer,
        "propose",
        lambda *args: ("SELECT ROUND(AVG(price),3) FROM products", []),
    )
    data = request(AVG, ROUND)
    assert data["repair_attempts"] == 1 and data["repair_status"] == "REPAIR_FAILED"
    attempt = data["repair_trace"][0]
    assert attempt["resolved"] and not attempt["accepted"]
    assert attempt["counterfactual"]["tests"][-1]["world"] == "holdout"
    assert attempt["counterfactual"]["tests"][-1]["status"] == "FAIL"


def test_two_pass_and_budget(monkeypatch):
    sql = "SELECT ROUND(SUM(price),0) FROM products"
    data = request(AVG, sql)
    assert data["repair_status"] == "REPAIRED" and data["repair_attempts"] == 2
    assert not data["repair_trace"][0]["accepted"]
    monkeypatch.setattr(settings, "repair_attempts", 1)
    data = request(AVG, sql)
    assert data["repair_status"] == "REPAIR_FAILED" and data["repair_attempts"] == 1


def test_false_scalar_claim():
    result = client.post(
        "/api/query",
        json=dict(
            question=AVG,
            database_id=SHOP,
            custom_sql=ROUND,
            autoheal=True,
            simulate_answer="The Avg(Price) is **1**.",
        ),
    ).json()
    assert result["repair_status"] == "REPAIRED"
    assert not result["verification"]["grounded"]


def test_generated_autoheal_default(monkeypatch):
    from app.core.nl_to_sql import NLToSQLEngine

    async def generated(**kwargs):
        return {"sql": ROUND, "provider_used": "test"}

    monkeypatch.setattr(NLToSQLEngine, "generate_sql", generated)
    data = client.post("/api/query", json={"question": AVG, "database_id": SHOP}).json()
    assert data["repair_status"] == "REPAIRED"
    assert data["generated_sql"] == ROUND
    assert data["verification"]["status"] == "VERIFIED"


def test_skipped_required_replay(monkeypatch):
    monkeypatch.setattr(settings, "max_query_rows", 12)
    result = request("Show customer city", "SELECT DISTINCT city FROM customers")
    assert result["repair_status"] == "REPAIR_FAILED"
    assert not result["repair_trace"][0]["accepted"]
    assert result["repair_trace"][0]["counterfactual"]["status"] == "INCONCLUSIVE"
