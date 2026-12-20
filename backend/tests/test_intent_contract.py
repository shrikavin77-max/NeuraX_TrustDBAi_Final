import pytest
from app.core.database_manager import db_manager
from app.core.intent_contract import extract_contract, extract_intent


@pytest.mark.parametrize(
    "question", ["Show recent orders", "Calculate revenue", "Show the best students"]
)
def test_ambiguity(question):
    schema = db_manager.introspect_schema(
        "college_records" if "students" in question else "ecommerce_store"
    )
    contract = extract_contract(question, schema)
    assert contract.ambiguities and not contract.complete


def test_unknown_reference():
    c = extract_contract(
        "Show students with charisma above 8",
        db_manager.introspect_schema("college_records"),
    )
    assert not c.complete and c.unresolved


def test_csv(tmp_path, monkeypatch):
    from app.core import database_manager

    monkeypatch.setattr(database_manager, "UPLOAD_DIR", tmp_path)
    source = tmp_path / "example.csv"
    source.write_text("name,units\nSam,4\nSam,3")
    key = db_manager.import_csv_to_sqlite(str(source), "inventory")
    try:
        schema = db_manager.introspect_schema(key)
        c = extract_contract("Show inventory with units above 2", schema)
        assert c.complete and c.method == "offline"
        assert c.filters[0].column == "inventory.units"
        assert c.filters[0].fragment in c.question
        assert extract_contract("Show inventory named Sam", schema).ambiguities
    finally:
        db_manager.unregister_database(key)


@pytest.mark.anyio
async def test_provider_rejects_unknown_field(monkeypatch):
    import httpx

    async def fake(*args, **kwargs):
        assert "SELECT" not in kwargs["json"]["prompt"]
        return httpx.Response(
            200, json={"response": '{"charisma":"students.imaginary"}'}
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", fake)
    c = await extract_intent(
        "Show students with charisma",
        db_manager.introspect_schema("college_records"),
        True,
    )
    assert not c.complete and "students.imaginary" not in c.attributes
