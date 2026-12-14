# ALAAV Write-up

## Problem
Cold-wave relief teams must choose where to deliver limited kits while time, stock and travel constraints compete with vulnerability and waiting.

## Solution
ALAAV combines explainable priority scoring with a deterministic hand-written allocation and route-construction engine. It proposes routes and compares them with a nearest-first baseline. Approval is explicit and audited.

## AWS
One SAM HTTP API fronts one Python Lambda. DynamoDB stores a synthetic operation in a single table. S3 holds benchmark and optional voice artifacts. Bedrock and Transcribe remain optional fallbacks.

## Engineering decisions
The repository abstraction supports MemoryRepo locally and DynamoRepo in AWS. The solver is isolated from infrastructure. The rules parser works without AI. A plan is proposed, not dispatched.

## Limitations
The demo uses synthetic people and reports. Delhi landmarks are geographic anchors only. Travel is a simple formula, the solver is heuristic, and priority is decision support rather than clinical triage.
