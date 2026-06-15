from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class CommandType(str, Enum):
    START_MINER = "start_miner"
    STOP_MINER = "stop_miner"
    RESTART_MINER = "restart_miner"
    SWITCH_POOL = "switch_pool"
    APPLY_SAFE_PROFILE = "apply_safe_profile"


class CommandStatus(str, Enum):
    PENDING = "pending"
    ACKNOWLEDGED = "acknowledged"
    FAILED = "failed"


@dataclass(frozen=True)
class GPUDevice:
    id: str
    name: str
    vendor: str
    memory_mb: int | None = None


@dataclass
class RigRecord:
    rig_id: str
    hostname: str
    os_name: str
    gpus: list[GPUDevice]
    last_seen: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class AgentCommand:
    rig_id: str
    command_type: CommandType
    payload: dict[str, object] = field(default_factory=dict)
    command_id: str = field(default_factory=lambda: str(uuid4()))
    status: CommandStatus = CommandStatus.PENDING
    result_message: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
