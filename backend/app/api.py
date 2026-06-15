from __future__ import annotations

from dataclasses import asdict

from app.control.models import AgentCommand, CommandType, GPUDevice
from app.control.store import ControlStore
from app.llm.ollama import OllamaClient
from app.llm.tools import MiningReadOnlyTools
from app.metrics import prometheus_metrics
from app.mining.models import WorkerTelemetry

store = ControlStore()

try:
    from fastapi import FastAPI, Response
    from pydantic import BaseModel
except ImportError:  # Allows unit tests to import this module without FastAPI installed.
    FastAPI = None  # type: ignore[assignment]
    Response = None  # type: ignore[assignment]
    BaseModel = object  # type: ignore[assignment,misc]


if FastAPI:
    app = FastAPI(title="Autonomous Mining Platform")
    try:
        from fastapi.middleware.cors import CORSMiddleware

        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=False,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    except ImportError:
        pass

    class RegisterRigRequest(BaseModel):
        rig_id: str
        hostname: str
        os_name: str
        gpus: list[dict[str, object]]

    class HeartbeatRequest(BaseModel):
        rig_id: str

    class TelemetryRequest(BaseModel):
        worker_id: str
        algorithm: str
        hashrate_hs: float
        accepted_shares: int
        rejected_shares: int
        stale_shares: int
        power_watts: float | None = None
        temperature_c: float | None = None

    class CreateCommandRequest(BaseModel):
        rig_id: str
        command_type: CommandType
        payload: dict[str, object] = {}

    class AckCommandRequest(BaseModel):
        rig_id: str
        command_id: str
        failed: bool = False
        result_message: str | None = None

    class LlmSummaryRequest(BaseModel):
        ollama_url: str = "http://localhost:11434"
        model: str = "llama3.1"

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/agent/register")
    def register_rig(request: RegisterRigRequest) -> dict[str, object]:
        gpus = [GPUDevice(**gpu) for gpu in request.gpus]
        record = store.register_rig(request.rig_id, request.hostname, request.os_name, gpus)
        return asdict(record)

    @app.post("/agent/heartbeat")
    def heartbeat(request: HeartbeatRequest) -> dict[str, str]:
        store.heartbeat(request.rig_id)
        return {"status": "ok"}

    @app.post("/agent/telemetry")
    def submit_telemetry(request: TelemetryRequest) -> dict[str, str]:
        store.submit_telemetry(WorkerTelemetry(**request.model_dump()))
        return {"status": "ok"}

    @app.get("/agent/{rig_id}/commands")
    def fetch_commands(rig_id: str) -> list[dict[str, object]]:
        return [asdict(command) for command in store.pending_commands(rig_id)]

    @app.post("/agent/commands/ack")
    def acknowledge_command(request: AckCommandRequest) -> dict[str, str]:
        store.acknowledge_command(
            request.rig_id,
            request.command_id,
            request.failed,
            request.result_message,
        )
        return {"status": "ok"}

    @app.post("/commands")
    def create_command(request: CreateCommandRequest) -> dict[str, object]:
        command = AgentCommand(
            rig_id=request.rig_id,
            command_type=request.command_type,
            payload=request.payload,
        )
        return asdict(store.enqueue_command(command))

    @app.get("/rigs")
    def list_rigs() -> list[dict[str, object]]:
        return [asdict(record) for record in store.rigs.values()]

    @app.get("/telemetry")
    def list_telemetry() -> list[dict[str, object]]:
        return [asdict(item) for item in store.telemetry.values()]

    @app.post("/llm/fleet-summary")
    def llm_fleet_summary(request: LlmSummaryRequest) -> dict[str, object]:
        context = MiningReadOnlyTools(store).fleet_status()
        prompt = (
            "You are a mining operations assistant. Summarize this fleet status, "
            "identify risks, and recommend safe next actions only. Do not suggest "
            f"wallet withdrawals or private key handling.\n\n{context}"
        )
        response = OllamaClient(request.ollama_url, request.model).generate(prompt)
        return {"summary": response, "context": context}

    @app.get("/metrics")
    def metrics() -> Response:
        return Response(prometheus_metrics(store), media_type="text/plain")
