from statistics import median
from time import perf_counter
from fastapi.testclient import TestClient
from app.main import app

with TestClient(app) as client:
    times = []
    for i in range(33):
        start = perf_counter()
        result = client.post("/api/query", json=dict(question="Who has the highest attendance?", database_id="college_records", provider="offline"))
        assert result.status_code == 200 and result.json()["evidence_dna"]
        times.append((perf_counter()-start)*1000)
    print("30 warm requests median ms", round(median(times[3:]), 3))
