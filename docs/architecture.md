# Architecture

## Phase 0 Foundation

The project is split into deployable boundaries:

- `backend`: central control API, mining orchestration, strategy, LLM tools, metrics.
- `agent`: Windows-first rig process that reports telemetry and executes safe commands.
- `infra`: local Docker services for backend, Prometheus, Grafana, Loki, Redis, and PostgreSQL.
- `frontend`: lightweight operator dashboard.
- `configs`: pool, wallet, miner, safety, and economics configuration.
- `tests`: unit tests for the core orchestration logic.

## Phase 1 Proof-of-Work Engine

The PoW engine is responsible for orchestration and accounting, not GPU hashing.

Production mining flow:

```text
pool/node job
  -> normalized MiningJob
  -> ProofOfWorkEngine job registry
  -> real miner adapter
  -> share result
  -> telemetry, value calculation, alerts, and audit trail
```

Python hashing remains a simulator for tests and demos only.

