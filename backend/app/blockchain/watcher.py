from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class BlockchainSnapshot:
    coin_symbol: str
    block_height: int | None
    network_difficulty: float | None
    block_reward: float | None
    network_hashrate_hs: float | None
    recorded_at: datetime
    source: str


class BlockchainWatcher:
    """Base interface for node RPC, explorer API, and pool API watchers."""

    coin_symbol: str

    def snapshot(self) -> BlockchainSnapshot:
        raise NotImplementedError


class ManualBlockchainWatcher(BlockchainWatcher):
    def __init__(
        self,
        coin_symbol: str,
        block_height: int | None = None,
        network_difficulty: float | None = None,
        block_reward: float | None = None,
        network_hashrate_hs: float | None = None,
        source: str = "manual",
    ) -> None:
        self.coin_symbol = coin_symbol
        self.block_height = block_height
        self.network_difficulty = network_difficulty
        self.block_reward = block_reward
        self.network_hashrate_hs = network_hashrate_hs
        self.source = source

    def snapshot(self) -> BlockchainSnapshot:
        return BlockchainSnapshot(
            coin_symbol=self.coin_symbol,
            block_height=self.block_height,
            network_difficulty=self.network_difficulty,
            block_reward=self.block_reward,
            network_hashrate_hs=self.network_hashrate_hs,
            recorded_at=datetime.now(timezone.utc),
            source=self.source,
        )

