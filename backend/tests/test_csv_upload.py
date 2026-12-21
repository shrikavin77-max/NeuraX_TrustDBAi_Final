import json

import pytest
from fastapi.testclient import TestClient

from app.api import routes_database
from app.core import database_manager
from app.core.public_demo import PublicDemo
from app.main import app

client = TestClient(app)
URL = "/api/databases/upload-csv"
CSV = b"product,price\r\nPen,10\r\nBook,30\r\n"


@pytest.fixture(autouse=True)
def temporary_uploads(monkeypatch, tmp_path):
    monkeypatch.setattr(routes_database, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(database_manager, "UPLOAD_DIR", tmp_path)
    # Isolate the temporary database registry from other tests.
    monkeypatch.setattr(database_manager.db_manager, "databases",
                        database_manager.db_manager.databases.copy())


@pytest.mark.parametrize(("filename", "table"), [
    ("Finale Sales (2026)_Q-1.csv", "Finale_Sales__2026__Q_1"),
    ("(Finale Sales)-Q_1.CSV", "Finale_Sales__Q_1"),
    ("-Sales_Q.csv", "Sales_Q"),
    ("Cafe\u0301 Sales.csv", "Café_Sales"),
])
def test_multipart_upload_and_query(filename, table):
    response = client.post(URL, files={"file": (filename, CSV, "text/csv")})
    assert response.status_code == 200, response.text
    uploaded = response.json()
    assert (uploaded["table_name"], uploaded["row_count"]) == (table, 2)
    db = uploaded["database_id"]
    assert db in {item["id"] for item in client.get("/api/databases").json()}
    result = client.post("/api/query", json={
        "database_id": db, "question": f"How many {table} are there?", "provider": "offline"
    }).json()
    assert result["database_id"] == db
    assert list(result["rows"][0].values()) == [2]
    assert result["verification"]["grounded"]
    receipt = result["evidence_dna"]
    assert client.post("/api/query/evidence/verify", json=receipt).json()["valid"]
    stages = {s["stage"]: s["data"] for s in json.loads(receipt["payload"])["chain"]}
    assert stages["request"]["database_id"] == db


@pytest.mark.parametrize(("filename", "content", "message"), [
    ("report.xlsx", CSV, "end in .csv"),
    ("().csv", CSV, "letter or number"),
    ("x" * 121 + ".csv", CSV, "120 characters"),
    ("../report.csv", CSV, "folder path"),
    (r"C:\\files\\report.csv", CSV, "folder path"),
    ("report.csv", b"", "header"),
    ("report.csv", b"a,b\n1,2,3\n", "Expected 2"),
    ("report.csv", b'a,b\n"unclosed,2', "malformed"),
    ("report.csv", b"a,b\n\xff,2", "UTF-8"),
    ("report.csv", b"a,b\n1,\x00", "null characters"),
])
def test_invalid_upload_leaves_no_files(filename, content, message, tmp_path):
    response = client.post(URL, files={"file": (filename, content, "text/csv")})
    assert response.status_code == 400, response.text
    assert message in response.json()["detail"]
    assert not list(tmp_path.iterdir())


def test_public_demo_refuses_real_multipart_upload(tmp_path):
    response = TestClient(PublicDemo(app)).post(
        URL, files={"file": ("(Finale Sales).csv", CSV, "text/csv")}
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Unavailable in the public demo."
    assert not list(tmp_path.iterdir())


def test_uploaded_categories_and_intent():
    groups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
    records = [(str(i), group, "G" if i % 2 else "H", "F" if i % 2 else "M", "Gold")
               for i, group in enumerate(groups, 1)]
    records.append(("9", "A+", "H", "M", "Silver"))
    data = "ID,BLOOD GROUP,Section,Gender,Reward_TIER\n" + "\n".join(",".join(r) for r in records)
    db = client.post(URL, files={"file": ("Roster April.csv", data, "text/csv")}).json()["database_id"]

    def ask(question):
        response = client.post("/api/query", json={"database_id": db, "question": question, "provider": "offline"})
        assert response.status_code == 200
        return response.json()

    for group in groups:
        result = ask(f"Show the students who have blood group {group}.")
        assert result["semantic_verdict"] == "ALIGNED"
        assert [r["id"] for r in result["rows"]] == [int(r[0]) for r in records if r[1] == group]
        assert all(r["blood_group"] == group for r in result["rows"])
    assert list(ask("How many students have blood group B+?")["rows"][0].values()) == [1]
    assert [r["id"] for r in ask("Show students from section G.")["rows"]] == [1, 3, 5, 7]
    assert [r["id"] for r in ask("Show female students with blood group A+.")["rows"]] == [1]
    assert [r["id"] for r in ask("Show rows where reward tier is Silver")["rows"]] == [9]
    for question in ("Show students with missing field G", "Show students with blood group A+ or O+",
                     "Show students with blood group A+ and unknown G", "Show students where section = G' OR 1=1"):
        result = ask(question)
        assert not result["rows"] and not result["sanitized_sql"]


def test_mixed_category_aliases_and_typos():
    data = b"ID,Blood_group,Club Name\n1,B+ve,BLUE\n2,B+,Blue\n3,b+VE,Red\n4,AB+,Blue\n5,B-ve,Green\n"
    db = client.post(URL, files={"file": ("Test Groups.csv", data, "text/csv")}).json()["database_id"]

    def ask(question):
        response = client.post("/api/query", json={"question": question, "database_id": db, "provider": "offline"})
        assert response.status_code == 200
        return response.json()

    for value in ("B+ve", "B positive", "b+"):
        result = ask(f"Show studnets with blodd group {value}")
        assert [row["id"] for row in result["rows"]] == [1, 2, 3]
        assert result["semantic_verdict"] == "ALIGNED"
    result = ask("List rows where club_name is blue and blood group B+")
    assert [row["id"] for row in result["rows"]] == [1, 2]
    assert list(ask("How many students have blood group B negative?")["rows"][0].values()) == [1]
    assert not ask("List rows with unknown column Blue")["rows"]


def test_informal_csv_intents():
    data = b"Gender,Blood Group,Team Code\nM,B+,Z\nF,B+,X\nM,A+,Y\n"
    db = client.post(URL, files={"file": ("Roster.csv", data, "text/csv")}).json()["database_id"]

    def ask(question):
        result = client.post("/api/query", json={"database_id": db, "question": question, "provider": "offline"}).json()
        assert result["semantic_verdict"] == "ALIGNED", question
        return result["rows"]

    for question in ("In the gender column M", "Gender M", "Show male students",
                     "Show students where gender is M", "List students with gender M",
                     "Only male students", "Sex m", "Gendr m"):
        assert [r["team_code"] for r in ask(question)] == ["Z", "Y"]
    assert list(ask("How many male students are there?")[0].values()) == [2]
    assert [r["team_code"] for r in ask("Gender M sorted by team code ascending")] == ["Y", "Z"]
    assert [r["team_code"] for r in ask("Show rows where gender male and blood group B+")] == ["Z"]
    assert {r["gender"]: r["COUNT(*)"] for r in ask("Count students by gender")} == {"M": 2, "F": 1}
    assert "Sample row:" not in database_manager.db_manager.get_schema_prompt_text(db)
