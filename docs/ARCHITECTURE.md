# ALAAV Architecture

```mermaid
flowchart LR
  UI[React command centre] -->|HTTP + X-Alaav-Key| API[FastAPI / one Lambda]
  API --> REPO{Repository}
  REPO -->|local| MEM[MemoryRepo]
  REPO -->|AWS| DDB[(DynamoDB single table)]
  API --> SOLVER[Pure-Python dispatch engine]
  API -. optional .-> BEDROCK[Bedrock]
  API -. stretch .-> S3[(S3 bench/voice)]
```

The frontend uses TanStack Query for state and 5-second dashboard polling. The API is implemented once and wrapped by Mangum for Lambda. The dispatch engine has no AWS or FastAPI imports. DynamoDB uses `PK`/`SK` keys and full operation loads with paginated queries.

Travel is an explicit assumption: 1.3 detour factor and 25 km/h night speed. No routing API is used.
