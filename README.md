# Autonomous Mining Platform

Windows-first GPU mining operations platform with a Proof-of-Work orchestration engine,
worker agent, central API, Prometheus/Grafana observability, and local Ollama integration
points.

This project does not try to bypass blockchain consensus. It automates proof-of-work
execution by controlling miners and measuring results.

## Current modules

- Phase 0 foundation:
  - project structure for backend, agent, frontend, infra, configs, docs, scripts, and tests
  - `.gitignore`, `pyproject.toml`, and `scripts/dev.ps1`
  - Docker Compose scaffold for local server services
- Phase 1 Proof-of-Work engine:
  - job registry and lifecycle tracking
  - mining session lifecycle tracking
  - accepted, rejected, stale, and error share accounting
  - independent target validation for submitted hashes
  - gross/net work value calculation
- `backend/app/mining/pow_engine.py` - proof-of-work orchestration engine
- `backend/app/mining/algorithms.py` - algorithm registry and local SHA-256d simulator
- `backend/app/mining/miner_process.py` - external miner process adapter
- `backend/app/mining/adapters.py` - lolMiner and BzMiner command adapters
- `backend/app/mining/models.py` - typed mining job/share/value models
- `backend/app/mining/demo.py` - local demo runner
- `backend/app/api.py` - FastAPI control API
- `agent/miner_agent` - Windows-first rig agent
  - NVIDIA telemetry via `nvidia-smi`
  - Windows display adapter fallback inventory
  - safe start, stop, restart, and pool-switch command runtime
  - temperature-limit shutdown
- `infra` - Docker Compose, Prometheus, Grafana, Loki, Redis, PostgreSQL
- `frontend/index.html` - lightweight first dashboard
- `configs/example.config.json` - starter mining configuration

## Run the local demo

```powershell
python .\backend\app\mining\demo.py
```

The demo creates a synthetic proof-of-work job, searches for valid nonces locally, and
prints accepted shares plus estimated value. It is intentionally small and meant for
testing the engine flow, not for real mining profitability.

Current demo output should include an accepted share, nonce, hash, hashrate, gross USD,
and net USD.

## Run tests

```powershell
$env:PYTHONPATH="C:\Users\USER\OneDrive\Desktop\miner\backend"
python -m unittest discover -s tests
```

## Run backend locally

```powershell
cd backend
pip install -r requirements.txt
$env:PYTHONPATH="C:\Users\USER\OneDrive\Desktop\miner\backend"
uvicorn app.api:app --host 0.0.0.0 --port 8000
```

Health check:

```powershell
curl http://localhost:8000/health
```

## Run the agent once

```powershell
$env:PYTHONPATH="C:\Users\USER\OneDrive\Desktop\miner\backend;C:\Users\USER\OneDrive\Desktop\miner\agent"
python .\agent\miner_agent\main.py --backend http://localhost:8000 --once
```

To allow safe start/stop commands, pass a config file:

```powershell
python .\agent\miner_agent\main.py --backend http://localhost:8000 --config .\configs\example.config.json
```

Edit wallet, pool, and miner executable paths before running a real miner.

## Run the local server package

```powershell
cd infra
docker compose up --build
```

Services:

- Backend: `http://localhost:8000`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

## Open the lightweight dashboard

After starting the backend, open:

```text
frontend/index.html
```
