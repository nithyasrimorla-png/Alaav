# ALAAV

ALAAV is an explainable NGO relief operations prototype for cold-wave emergencies.

> Synthetic demo data. Decision support only. A human must confirm before any real-world dispatch.

## Problem and solution
The platform prioritizes vulnerable reports, constructs fair dispatch routes, explains every proposed stop, and compares against a nearest-first baseline. It never auto-dispatches.

## Local run

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The default repository is memory-only and does not require AWS.

The frontend sends API requests to `/api` and Vite proxies them to
`http://127.0.0.1:8000`; no public backend URL is required. The Codespaces
devcontainer keeps the backend port private and exposes only the frontend.

## Tests and benchmark

```bash
cd backend
python -m pytest -q
python -m eval.run_benchmark --quick
python -m eval.run_benchmark
```

Benchmark figures must come from this harness. Only held-out seed output (1000-1049) should be reported as evaluation results.

The benchmark CLI persists its latest synthetic result to
`backend/data/benchmark_latest.json`; the API and Benchmark page read that
artifact. The file is local-only and is ignored by Git.

Held-out seed run (actual, synthetic): mean priority-weighted improvement `1765.84`, 95% CI `±173.97`, win rate `100%` over 50 held-out seeds. In this run, nearest-first did not win any scenario.

## Architecture
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The system uses one FastAPI application/wrapped Lambda, DynamoDB single-table storage, S3 artifacts and an isolated pure-Python solver.

## Key API routes
- `GET /health`
- `POST /operations`, `GET /operations/{id}`
- `POST /operations/{id}/seed`
- `POST /operations/{id}/reports`
- `POST /reports/parse`
- `POST /operations/{id}/plan`
- `POST /operations/{id}/compare`
- `POST /operations/{id}/plan/{version}/approve`
- `GET /operations/{id}/export/{version}?format=csv`
- `GET /operations/{id}/audit`
- `GET /operations/{id}/sensitivity`

All mutation routes accept `X-Alaav-Key` when `SHARED_SECRET` is configured.

## Deployment

```bash
cp .env.example .env
sam build --use-container -t infra/template.yaml
sam deploy --config-file infra/samconfig.toml
```

On Windows, run `scripts/deploy.ps1`. Pydantic compiled wheels should target Linux; `sam build --use-container` performs the Linux build. Alternative: pip with `--platform manylinux2014_x86_64 --only-binary=:all:`.

## AWS services
| Service | Why |
|---|---|
| API Gateway HTTP API | Small serverless HTTP surface |
| Lambda | One application/process, no microservices |
| DynamoDB | Single-table operation state and audit |
| S3 | Benchmark artifacts and optional voice uploads |
| Bedrock | Optional report parser |
| Transcribe | Optional stretch voice intake |
| CloudWatch | Lambda logs |

## Algorithm
Priority combines exposure, vulnerability, scale and waiting. A report is reached by descending priority, kits are allocated from feasible depots, and local insertion/transfer improves the objective. Travel uses a 1.3 detour factor at 25 km/h. This is heuristic, not optimal.

## Limitations and ethics
All reports, depots, teams and people are fictional. Real Delhi landmarks are only location anchors. Travel, weather, service time and priority thresholds are assumptions. This is not clinical triage or an emergency dispatch system. A human must approve every plan.
