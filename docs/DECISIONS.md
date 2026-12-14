# Engineering Decisions

- 2026-12-14: Kept the implementation on a simple dataclass/domain model and in-memory repository for local operation, with DynamoDB as the later production repository.
- 2026-12-14: The demo uses one FastAPI application and one Lambda; no queues or streaming services.
- 2026-12-14: All synthetic people and organizations are fictional. Real Delhi landmarks are used only as geographic anchors.
