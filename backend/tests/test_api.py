from fastapi.testclient import TestClient
from app import main
from app.main import app
from app.services.repo_memory import MemoryRepo


client = TestClient(app)


def test_codespaces_cors_preflight():
    origin = "https://super-fiesta-wr6q9v6xrvq9cg6xj-5173.app.github.dev"
    response = client.options(
        "/operations",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-alaav-key",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert response.headers["access-control-allow-credentials"] == "true"
    assert "POST" in response.headers["access-control-allow-methods"]
    assert "content-type" in response.headers["access-control-allow-headers"]
    assert "x-alaav-key" in response.headers["access-control-allow-headers"]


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


def test_benchmark_latest_reads_persisted_result(tmp_path, monkeypatch):
    benchmark_repo = MemoryRepo(tmp_path / "benchmark.json")
    benchmark_repo.save_benchmark({
        "seeds": [0],
        "mean_improvement": 12.5,
        "ci95": 0,
        "win_rate": 1,
        "rows": [],
        "synthetic": True,
    })
    monkeypatch.setattr(main, "repo", benchmark_repo)

    response = client.get("/benchmark/latest")

    assert response.status_code == 200
    assert response.json()["result"]["mean_improvement"] == 12.5
    assert response.json()["result"]["synthetic"] is True
