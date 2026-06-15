from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


class MiningJobStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    COMPLETED = "completed"


class ShareStatus(str, Enum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    STALE = "stale"
    ERROR = "error"


@dataclass(frozen=True)
class MiningJob:
    """Normalized proof-of-work job from a pool, node, or simulator."""

    algorithm: str
    target_hex: str
    payload_hex: str
    job_id: str = field(default_factory=lambda: str(uuid4()))
    source: str = "local"
    height: int | None = None
    reward_coin: float | None = None
    coin_symbol: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _validate_hex("payload_hex", self.payload_hex)
        _validate_hex("target_hex", self.target_hex)

    @property
    def is_expired(self) -> bool:
        return self.expires_at is not None and datetime.now(timezone.utc) >= self.expires_at


@dataclass(frozen=True)
class NonceResult:
    job_id: str
    nonce: int
    hash_hex: str
    meets_target: bool
    worker_id: str
    checked_hashes: int
    elapsed_seconds: float


@dataclass(frozen=True)
class ShareResult:
    job_id: str
    status: ShareStatus
    nonce: int | None
    hash_hex: str | None
    worker_id: str
    reason: str | None = None
    submitted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class MiningSession:
    session_id: str
    worker_id: str
    miner_name: str
    algorithm: str
    pool_name: str
    coin_symbol: str
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: datetime | None = None

    @property
    def is_active(self) -> bool:
        return self.ended_at is None


@dataclass(frozen=True)
class JobSummary:
    job_id: str
    status: MiningJobStatus
    accepted_shares: int
    rejected_shares: int
    stale_shares: int
    error_shares: int


@dataclass(frozen=True)
class WorkValue:
    coin_symbol: str
    gross_coin: float
    coin_price_usd: float
    electricity_cost_usd: float
    pool_fee_percent: float

    @property
    def gross_usd(self) -> float:
        return self.gross_coin * self.coin_price_usd

    @property
    def pool_fee_usd(self) -> float:
        return self.gross_usd * (self.pool_fee_percent / 100)

    @property
    def net_usd(self) -> float:
        return self.gross_usd - self.pool_fee_usd - self.electricity_cost_usd


@dataclass(frozen=True)
class WorkerTelemetry:
    worker_id: str
    algorithm: str
    hashrate_hs: float
    accepted_shares: int
    rejected_shares: int
    stale_shares: int
    power_watts: float | None = None
    temperature_c: float | None = None
    recorded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def _validate_hex(name: str, value: str) -> None:
    if not value:
        raise ValueError(f"{name} must not be empty.")
    if len(value) % 2 != 0:
        raise ValueError(f"{name} must contain an even number of hex characters.")
    try:
        bytes.fromhex(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be valid hexadecimal.") from exc
