from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_health_and_seed_plan_flow():
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["synthetic"] is True
    created = client.post("/operations", json={"name": "API Test"})
    assert created.status_code == 200
    operation_id = created.json()["id"]
    seed = client.post(f"/operations/{operation_id}/seed")
    assert seed.status_code == 200
    plan = client.post(f"/operations/{operation_id}/plan", json={"strategy": "alaav", "seed": 42})
    assert plan.status_code == 200
    assert plan.json()["strategy"] == "alaav"
