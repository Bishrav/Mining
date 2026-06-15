# Phase Roadmap

## Implemented foundation

- Proof-of-Work simulator and share/value tracking.
- Phase 0 project structure, `.gitignore`, `pyproject.toml`, and development helper script.
- Phase 1 job lifecycle tracking, session summaries, stale job handling, and target validation.
- Miner adapter command generation for lolMiner and BzMiner.
- Windows-first agent skeleton with NVIDIA telemetry through `nvidia-smi`.
- Phase 2 worker runtime with safe command execution, command result acknowledgements,
  fallback Windows GPU inventory, and temperature shutdown.
- FastAPI control API for rig registration, telemetry, commands, and Prometheus metrics.
- Docker Compose scaffolding for backend, Prometheus, Grafana, Loki, Redis, and PostgreSQL.
- Ollama client and read-only mining tool context.

## Next production step

Wire one real Windows rig to the backend, configure one pool and wallet in
`configs/example.config.json`, then connect the agent command loop to start/stop an
actual miner process through the adapter registry.
