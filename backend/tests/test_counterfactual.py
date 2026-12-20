import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.counterfactual import counterfactual
from app.core.database_manager import db_manager
from app.core.intent_contract import extract_contract
from app.core.sql_auditor import audit_sql

client = TestClient(app)


def request(question, sql, db="ecommerce_store", path="/api/query/semantic-audit"):
    response = client.post(
        path,
        json={
            "database_id": db,
            "question": question,
            "custom_sql": sql,
            "provider": "offline",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize(
    "question,correct,incorrect",
    [
        (
            "Show completed orders",
            "SELECT * FROM orders WHERE status='Completed'",
            "SELECT * FROM orders",
        ),
        (
            "Show products with price above 10",
            "SELECT name FROM products WHERE price>10",
            "SELECT name FROM products WHERE price>=10",
        ),
        (
            "Top 5 products by price",
            "SELECT name,price FROM products ORDER BY price DESC LIMIT 5",
            "SELECT name,price FROM products ORDER BY price ASC LIMIT 5",
        ),
        (
            "Top 3 products by price",
            "SELECT * FROM products ORDER BY price DESC LIMIT 3",
            "SELECT * FROM products ORDER BY price DESC LIMIT 2",
        ),
        (
            "Average price of products",
            "SELECT AVG(price) FROM products",
            "SELECT SUM(price) FROM products",
        ),
        (
            "Sum of total amount for orders",
            "SELECT SUM(total_amount) FROM orders",
            "SELECT MAX(total_amount) FROM orders",
        ),
        (
            "Show distinct customer city",
            "SELECT DISTINCT city FROM customers",
            "SELECT city FROM customers",
        ),
        (
            "Show orders from 2026-01-01 to 2026-01-10",
            "SELECT * FROM orders WHERE order_date BETWEEN '2026-01-01' AND '2026-01-10'",
            "SELECT * FROM orders WHERE order_date>'2026-01-01' AND order_date<='2026-01-10'",
        ),
        (
            "Show customer names and orders",
            "SELECT c.name,o.order_id FROM customers c JOIN orders o ON o.customer_id=c.customer_id",
            "SELECT c.name,o.order_id FROM customers c JOIN orders o ON o.order_id=c.customer_id",
        ),
    ],
)
def test_differential_pairs(question, correct, incorrect):
    good = request(question, correct)["counterfactual"]
    assert good["status"] == "PASSED", good
    assert [t["world"] for t in good["tests"]] == [
        "boundary",
        "permutation",
        "duplicates",
        "empty",
    ]
    bad = request(question, incorrect)["counterfactual"]
    assert bad["status"] == "COUNTEREXAMPLE", bad
    witness = bad["tests"][-1]["witness"]
    assert witness["expected"] != witness["observed"]


def test_precision_counterexample_overrules_static_alignment():
    q = "Average price of products"
    sql = "SELECT ROUND(AVG(price), 0) FROM products"
    data = request(q, sql, path="/api/query")
    assert data["semantic_verdict"] == "ALIGNED"
    assert data["counterfactual"]["status"] == "COUNTEREXAMPLE"
    assert data["verification"]["status"] == "UNVERIFIED"
    assert not data["verification"]["grounded"]
    assert (
        client.get("/api/history").json()[0]["counterfactual_status"]
        == "COUNTEREXAMPLE"
    )
    w = data["counterfactual"]["tests"][0]["witness"]
    prices = [r["products.price"] for r in w["synthetic_inputs"]["products"]]
    assert w["expected"] == [sum(prices) / len(prices)]
    assert w["observed"] == [7.0]


def test_isolated_connections_and_no_source_samples(monkeypatch):
    schema = db_manager.introspect_schema("ecommerce_store")
    q = "Count orders by status"
    sql = "SELECT status, count(*) FROM orders GROUP BY status"
    c = extract_contract(q, schema)
    audit = audit_sql(c, sql, schema)
    for table in schema["tables"]:
        table["sample_rows"] = [{"status": "private sentinel"}]
    connections = []
    original = sqlite3.connect

    def track(path, *args, **kwargs):
        assert path == ":memory:"
        db = original(path, *args, **kwargs)
        connections.append(db)
        return db

    monkeypatch.setattr(sqlite3, "connect", track)
    outcome = counterfactual.evaluate(c, sql, audit, schema)
    assert outcome["status"] == "PASSED" and len(connections) == 4
    assert "private sentinel" not in str(outcome)
    for db in connections:
        with pytest.raises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")


def test_skip_and_policy():
    for q, sql in [
        ("Show recent orders", "SELECT * FROM orders"),
        ("Show orders", "SELECT * FROM orders UNION SELECT * FROM orders"),
    ]:
        r = request(q, sql)["counterfactual"]
        assert r["status"] == "SKIPPED" and r["executed"] == 0
    assert (
        client.post(
            "/api/query/semantic-audit",
            json={
                "question": "Show orders",
                "database_id": "ecommerce_store",
                "custom_sql": "DELETE FROM orders",
            },
        ).status_code
        == 403
    )


def test_repeatable_and_source_unchanged():
    path = Path(db_manager.databases["ecommerce_store"]["file_path"])
    before = path.read_bytes()
    results = [
        request("Show completed orders", "SELECT * FROM orders")["counterfactual"][
            "tests"
        ]
        for _ in range(2)
    ]
    assert results[0] == results[1]
    assert path.read_bytes() == before


def test_failure_does_not_pass(monkeypatch):
    import app.core.counterfactual as module

    def fail(*args):
        raise sqlite3.OperationalError("private diagnostic")

    monkeypatch.setattr(module, "run_world", fail)
    result = request("Show orders", "SELECT * FROM orders")["counterfactual"]
    assert result["status"] == "INCONCLUSIVE"
    assert result["executed"] == 0 and "private diagnostic" not in str(result)
