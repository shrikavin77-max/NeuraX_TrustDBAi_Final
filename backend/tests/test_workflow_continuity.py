"""The same SQL and schema must be identifiable in every signed stage."""
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def evidence(result):
    receipt = result["evidence_dna"]
    assert client.post("/api/query/evidence/verify", json=receipt).json()["valid"]
    body = json.loads(receipt["payload"])
    assert body["header"]["receipt_id"]
    stages = {step["stage"]: step["data"] for step in body["chain"]}
    assert stages["request"]["question"] == result["question"]
    assert stages["request"]["database_id"] == result["database_id"]
    assert stages["candidate"]["original_sql"] == result["generated_sql"]
    assert stages["intent"] == result["intent_contract"]
    assert stages["final_audit"]["counterfactual"] == result["counterfactual"]
    assert stages["final_audit"]["final_sql"] == result["final_sql"]
    assert stages["repair"]["repair_status"] == result["repair_status"]
    return stages


@pytest.mark.parametrize("db,question", [
    ("college_records", "Who has the highest attendance?"),
    ("ecommerce_store", "Average price of products."),
])
def test_correct_query_needs_no_repair(db, question):
    request = dict(database_id=db, question=question, provider="offline")
    result = client.post("/api/query", json=request).json()
    assert evidence(result)["execution"]["status"] == "EXECUTED"
    request.update(custom_sql=result["generated_sql"], autoheal=True)
    replay = client.post("/api/query/semantic-audit", json=request).json()
    assert evidence(replay)["execution"]["status"] == "SKIPPED"
    for item in (result, replay):
        assert item["database_id"] == db and item["question"] == question
        assert item["generated_sql"] == request["custom_sql"]
        assert item["counterfactual"]["status"] == "PASSED"
        assert item["repair_status"] == "NOT_REQUIRED"
        assert item["repair_attempts"] == 0


@pytest.mark.parametrize("question,sql", [
    ("Average price of products", "SELECT ROUND(AVG(price), 0) FROM products"),
    ("Average price of products", "SELECT SUM(price) FROM products"),
    ("Show completed orders", "SELECT * FROM orders"),
])
def test_synthetic_receipt_records_challenge_and_repair(question, sql):
    for repair in (False, True):
        result = client.post("/api/query/semantic-audit", json=dict(
            question=question, database_id="ecommerce_store", custom_sql=sql, autoheal=repair
        )).json()
        stages = evidence(result)
        assert stages["original_audit"]["counterfactual"]["status"] == "COUNTEREXAMPLE"
        assert stages["execution"]["status"] == "SKIPPED"
        assert not stages["execution"]["rows"]
        assert stages["decision"]["outcome"] == "SYNTHETIC_ONLY"
        if repair:
            assert result["repair_status"] == "REPAIRED"
            assert result["counterfactual"]["status"] == "PASSED"
        else:
            assert result["repair_attempts"] == 0


def test_unsupported_ask_abstains():
    result = client.post("/api/query", json=dict(
        database_id="college_records", provider="offline",
        question="Compose an emotional sonnet about the rainy monsoon season in Paris",
    )).json()
    assert evidence(result)["execution"]["status"] == "SKIPPED"
    assert result["counterfactual"]["status"] == "SKIPPED"
    assert result["repair_status"] == "SKIPPED"
