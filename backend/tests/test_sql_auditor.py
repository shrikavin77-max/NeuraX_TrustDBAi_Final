import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database_manager import db_manager
from app.core.intent_contract import extract_contract
from app.core.sql_auditor import audit_sql

client = TestClient(app)


def compare(q, sql, db="ecommerce_store"):
    schema = db_manager.introspect_schema(db)
    return audit_sql(extract_contract(q, schema), sql, schema)


@pytest.mark.parametrize(
    "q,sql",
    [
        ("Show orders", "SELECT * FROM orders"),
        ("Count orders", "SELECT COUNT(order_id) FROM orders"),
        ("Sum of total amount for orders", "SELECT SUM(total_amount) FROM orders"),
        ("Average price of products", "SELECT ROUND(AVG(p.price),2) FROM products p"),
        ("Minimum price of products", "SELECT MIN(price) FROM products"),
        ("Maximum price of products", "SELECT MAX(price) FROM products"),
        ("Show completed orders", "SELECT * FROM orders WHERE status='Completed'"),
        (
            "Show orders where status is Completed and total amount above 100",
            "SELECT * FROM orders WHERE 100.0 < total_amount AND status='Completed'",
        ),
        (
            "Show orders from 2026-01-01 to 2026-06-01",
            "SELECT * FROM orders WHERE order_date BETWEEN '2026-01-01' AND '2026-06-01'",
        ),
        (
            "Count orders by status",
            "SELECT status,COUNT(*) AS n FROM orders GROUP BY status",
        ),
        (
            "Top 3 products by price",
            "SELECT name,price AS cost FROM products ORDER BY cost DESC LIMIT 3",
        ),
        (
            "Show customer names and orders",
            "SELECT c.name,o.order_id FROM customers c JOIN orders o ON o.customer_id=c.customer_id",
        ),
        ("Show distinct customer city", "SELECT DISTINCT city FROM customers"),
        ("Show product names", "WITH p AS (SELECT * FROM products) SELECT name FROM p"),
        (
            "Show product names",
            "SELECT title FROM (SELECT name AS title FROM products) AS p",
        ),
    ],
)
def test_aligned(q, sql):
    result = compare(q, sql)
    assert result.verdict == "ALIGNED", [s for s in result.checks if s.status != "PASS"]


@pytest.mark.parametrize(
    "q,sql,code",
    [
        ("Show completed orders", "SELECT * FROM orders", "MISSING_FILTER"),
        (
            "Show completed orders",
            "SELECT * FROM orders WHERE status='Pending'",
            "WRONG_FILTER_VALUE",
        ),
        (
            "Average price of products",
            "SELECT SUM(price) FROM products",
            "WRONG_AGGREGATION",
        ),
        (
            "Average price of products",
            "SELECT AVG(rating) FROM products",
            "WRONG_METRIC",
        ),
        (
            "Show products with price above 100",
            "SELECT * FROM products WHERE price>=100",
            "WRONG_COMPARISON_OPERATOR",
        ),
        ("Show orders", "SELECT * FROM products", "WRONG_TABLE"),
        ("Count orders by status", "SELECT COUNT(*) FROM orders", "WRONG_GROUPING"),
        (
            "Top 3 products by price",
            "SELECT * FROM products ORDER BY price LIMIT 3",
            "WRONG_SORT_DIRECTION",
        ),
        (
            "Top 3 products by price",
            "SELECT * FROM products ORDER BY price DESC LIMIT 1",
            "WRONG_LIMIT",
        ),
        (
            "Show orders",
            "SELECT * FROM orders WHERE status='Pending'",
            "UNEXPECTED_FILTER",
        ),
        (
            "Show distinct customer city",
            "SELECT city FROM customers",
            "DISTINCT_MISMATCH",
        ),
        (
            "Show customer names and orders",
            "SELECT c.name FROM customers c JOIN orders o ON o.order_id=c.customer_id",
            "JOIN_MISMATCH",
        ),
    ],
)
def test_executable_mismatch(q, sql, code):
    db_manager.execute_query("ecommerce_store", sql)
    audit = compare(q, sql)
    assert audit.verdict == "MISMATCH"
    assert code in [s.category for s in audit.checks if s.status == "FAIL"]


def test_unsupported_and_cap():
    assert (
        compare(
            "Show orders", "SELECT * FROM orders UNION SELECT * FROM orders"
        ).verdict
        == "INCONCLUSIVE"
    )
    assert (
        compare(
            "Top 200 products by price",
            "SELECT * FROM products ORDER BY price DESC LIMIT 100",
        ).verdict
        == "INCONCLUSIVE"
    )
    assert (
        compare("Show recent orders", "SELECT * FROM orders").verdict
        == "CLARIFICATION_REQUIRED"
    )


def test_history_and_gate():
    body = {
        "database_id": "college_records",
        "question": "Top 5 students by CGPA",
        "custom_sql": "SELECT name,cgpa FROM students ORDER BY cgpa DESC LIMIT 1",
    }
    data = client.post("/api/query", json=body).json()
    assert data["rows"] and not data["verification"]["grounded"]
    assert (
        data["semantic_verdict"]
        == client.get("/api/history").json()[0]["semantic_verdict"]
        == "MISMATCH"
    )
    assert data["verification"]["status"] == "UNVERIFIED"
    body["custom_sql"] = "SELECT name,cgpa FROM students ORDER BY cgpa DESC LIMIT 5"
    correct = client.post("/api/query/semantic-audit", json=body).json()
    assert correct["intent_contract"] == data["intent_contract"]
    assert correct["semantic_verdict"] == "ALIGNED"
    body["custom_sql"] = "DELETE FROM students"
    assert client.post("/api/query/semantic-audit", json=body).status_code == 403


@pytest.mark.parametrize(
    "question,sql,db,verdict",
    [
        (
            "Show orders in 2026",
            "SELECT * FROM orders WHERE order_date >= '2026-01-01' AND order_date < '2027-01-01'",
            "ecommerce_store",
            "ALIGNED",
        ),
        (
            "Show orders from 2026-01-01 to 2026-03-01",
            "SELECT * FROM orders WHERE order_date BETWEEN '2026-01-01' AND '2026-03-31'",
            "ecommerce_store",
            "MISMATCH",
        ),
        (
            "Show students with CGPA above 8",
            "SELECT * FROM students WHERE cgpa >= 8",
            "college_records",
            "MISMATCH",
        ),
        (
            "Show the best students",
            "SELECT * FROM students ORDER BY cgpa DESC LIMIT 5",
            "college_records",
            "CLARIFICATION_REQUIRED",
        ),
        (
            "Show treatments with cost below 100",
            "SELECT * FROM treatments WHERE cost<100",
            "hospital_records",
            "ALIGNED",
        ),
        (
            "Show patients with age at least 30",
            "SELECT * FROM patients WHERE age>=30",
            "healthcare",
            "ALIGNED",
        ),
        (
            "Show accounts with balance above 5000",
            "SELECT * FROM accounts WHERE balance>5000",
            "banking_finance",
            "ALIGNED",
        ),
        (
            "Show orders",
            "SELECT * FROM orders WHERE status='Completed' OR status='Pending'",
            "ecommerce_store",
            "INCONCLUSIVE",
        ),
        (
            "Show orders",
            "SELECT ROW_NUMBER() OVER (ORDER BY order_id) FROM orders",
            "ecommerce_store",
            "INCONCLUSIVE",
        ),
        (
            "Show orders",
            "SELECT * FROM orders WHERE order_id IN (SELECT order_id FROM order_items)",
            "ecommerce_store",
            "INCONCLUSIVE",
        ),
    ],
)
def test_controlled_sql(question, sql, db, verdict):
    result = client.post(
        "/api/query/semantic-audit",
        json={"database_id": db, "question": question, "custom_sql": sql},
    )
    assert result.status_code == 200
    assert result.json()["semantic_verdict"] == verdict, result.json()[
        "intent_contract"
    ]


def test_implicit_cap(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "max_query_rows", 2)
    data = client.post(
        "/api/query",
        json={
            "database_id": "college_records",
            "question": "Show students",
            "custom_sql": "SELECT * FROM students",
        },
    ).json()
    assert data["semantic_verdict"] == "INCONCLUSIVE"
    assert data["semantic_checks"][-1]["category"] == "SAFETY_CAP"
    assert not data["verification"]["grounded"]
