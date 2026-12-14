# ALAAV Agent Instructions

- Build and preserve a working decision-support prototype only; never enable real emergency dispatch.
- Keep all demo data labelled synthetic.
- The solver must remain pure Python and deterministic.
- Use MemoryRepo for all local/API tests and DynamoRepo only for AWS deployment.
- Never require Bedrock or Transcribe for core flows.
- Plans are proposed until explicit human approval and audit logging.
- Run `cd backend && python -m pytest -q` and `cd frontend && npm test && npm run build` after changes.
