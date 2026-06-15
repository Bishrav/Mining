from __future__ import annotations

from datetime import datetime, timezone

from app.control.models import AgentCommand, CommandStatus, GPUDevice, RigRecord
from app.mining.models import WorkerTelemetry


class ControlStore:
    """In-memory control-plane store for the first local package.

    PostgreSQL persistence will replace this store once the API contract stabilizes.
    """

    def __init__(self) -> None:
        self.rigs: dict[str, RigRecord] = {}
        self.commands: dict[str, list[AgentCommand]] = {}
        self.telemetry: dict[str, WorkerTelemetry] = {}
        self.events: list[dict[str, object]] = []

    def register_rig(
        self,
        rig_id: str,
        hostname: str,
        os_name: str,
        gpus: list[GPUDevice],
    ) -> RigRecord:
        record = RigRecord(rig_id=rig_id, hostname=hostname, os_name=os_name, gpus=gpus)
        self.rigs[rig_id] = record
        return record

    def heartbeat(self, rig_id: str) -> None:
        if rig_id in self.rigs:
            self.rigs[rig_id].last_seen = datetime.now(timezone.utc)

    def enqueue_command(self, command: AgentCommand) -> AgentCommand:
        self.commands.setdefault(command.rig_id, []).append(command)
        return command

    def pending_commands(self, rig_id: str) -> list[AgentCommand]:
        return [
            command
            for command in self.commands.get(rig_id, [])
            if command.status == CommandStatus.PENDING
        ]

    def acknowledge_command(
        self,
        rig_id: str,
        command_id: str,
        failed: bool = False,
        result_message: str | None = None,
    ) -> None:
        for command in self.commands.get(rig_id, []):
            if command.command_id == command_id:
                command.status = CommandStatus.FAILED if failed else CommandStatus.ACKNOWLEDGED
                command.result_message = result_message
                command.updated_at = datetime.now(timezone.utc)
                return
        raise ValueError(f"Command '{command_id}' not found for rig '{rig_id}'.")

    def submit_telemetry(self, telemetry: WorkerTelemetry) -> None:
        self.telemetry[telemetry.worker_id] = telemetry

    def append_event(self, event: dict[str, object]) -> None:
        self.events.append({"recorded_at": datetime.now(timezone.utc).isoformat(), **event})
