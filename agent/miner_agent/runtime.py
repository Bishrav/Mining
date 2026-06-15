from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from app.config import PlatformConfig, load_config
from app.control.models import CommandType
from app.mining.adapters import MinerProfile, default_miner_adapter_registry
from app.mining.miner_process import MinerCommand, MinerProcess

from miner_agent.hardware import LocalGPU


class MinerProcessLike(Protocol):
    @property
    def is_running(self) -> bool: ...

    def start(self) -> None: ...

    def stop(self, timeout_seconds: float = 10) -> None: ...


@dataclass(frozen=True)
class CommandExecutionResult:
    command_type: str
    success: bool
    message: str


@dataclass(frozen=True)
class MinerRuntimeStatus:
    running: bool
    miner_name: str | None
    failure_count: int
    last_error: str | None


class AgentRuntime:
    """Executes safe mining commands from the control plane."""

    def __init__(
        self,
        config: PlatformConfig,
        process_factory: Callable[[MinerCommand], MinerProcessLike] = MinerProcess,
    ) -> None:
        self.config = config
        self.adapters = default_miner_adapter_registry()
        self.process_factory = process_factory
        self.current_miner: MinerProcessLike | None = None
        self.current_miner_name: str | None = None
        self.current_payload: dict[str, object] | None = None
        self.failure_count = 0
        self.last_error: str | None = None

    @classmethod
    def from_config_path(cls, path: str | Path) -> "AgentRuntime":
        return cls(load_config(path))

    def execute(self, command: dict[str, object]) -> CommandExecutionResult:
        command_type = command.get("command_type")
        payload = command.get("payload", {})
        if not isinstance(payload, dict):
            payload = {}

        try:
            if command_type == CommandType.START_MINER.value:
                self.start_miner(payload)
                return CommandExecutionResult(str(command_type), True, "Miner started.")
            if command_type == CommandType.STOP_MINER.value:
                self.stop_miner()
                return CommandExecutionResult(str(command_type), True, "Miner stopped.")
            if command_type == CommandType.RESTART_MINER.value:
                self.stop_miner()
                self.start_miner(payload)
                return CommandExecutionResult(str(command_type), True, "Miner restarted.")
            if command_type == CommandType.SWITCH_POOL.value:
                self.stop_miner()
                self.start_miner(payload)
                return CommandExecutionResult(str(command_type), True, "Pool switch applied.")
            if command_type == CommandType.APPLY_SAFE_PROFILE.value:
                return CommandExecutionResult(str(command_type), True, "Safe profile acknowledged.")
            raise ValueError(f"Unsupported command type: {command_type}")
        except Exception as exc:
            self.failure_count += 1
            self.last_error = str(exc)
            return CommandExecutionResult(str(command_type), False, str(exc))

    def start_miner(self, payload: dict[str, object]) -> None:
        if self.current_miner and self.current_miner.is_running:
            return

        miner_name = str(payload.get("miner_name", "lolminer")).lower()
        profile_name = str(payload.get("profile_name", "default"))
        pool = self.config.primary_pool()
        wallet = self.config.wallet_for(pool.coin_symbol)
        miner = self.config.miner(miner_name)
        profile = MinerProfile(
            name=profile_name,
            miner_name=miner_name,
            algorithm=pool.algorithm,
            device_filter=tuple(str(item) for item in payload.get("devices", ()) or ()),
        )
        adapter = self.adapters.get(miner_name)
        self.current_miner = self.process_factory(adapter.build_command(miner, pool, wallet, profile))
        self.current_miner_name = miner_name
        self.current_payload = dict(payload)
        self.current_miner.start()
        self.last_error = None

    def stop_miner(self) -> None:
        if self.current_miner:
            self.current_miner.stop()
            self.current_miner = None
            self.current_miner_name = None
            self.current_payload = None

    def enforce_safety(self, gpus: list[LocalGPU]) -> list[str]:
        actions: list[str] = []
        overheated = [
            gpu
            for gpu in gpus
            if gpu.temperature_c is not None and gpu.temperature_c >= self.config.safety.max_gpu_temp_c
        ]
        if overheated and self.current_miner and self.current_miner.is_running:
            self.stop_miner()
            gpu_names = ", ".join(gpu.id for gpu in overheated)
            actions.append(f"Stopped miner because GPU temperature limit was reached: {gpu_names}.")
        return actions

    def supervise(self) -> list[str]:
        if not self.current_miner or self.current_miner.is_running:
            return []
        if self.failure_count >= self.config.safety.restart_after_failures:
            self.last_error = "Miner stopped and restart limit has been reached."
            return [self.last_error]
        payload = dict(self.current_payload or {})
        self.failure_count += 1
        self.current_miner = None
        self.start_miner(payload)
        return [f"Miner exited unexpectedly; restarted attempt {self.failure_count}."]

    def status(self) -> MinerRuntimeStatus:
        return MinerRuntimeStatus(
            running=bool(self.current_miner and self.current_miner.is_running),
            miner_name=self.current_miner_name,
            failure_count=self.failure_count,
            last_error=self.last_error,
        )
