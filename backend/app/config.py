from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class PoolConfig:
    name: str
    url: str
    algorithm: str
    coin_symbol: str
    fee_percent: float = 1.0


@dataclass(frozen=True)
class WalletConfig:
    coin_symbol: str
    address: str
    worker_name: str


@dataclass(frozen=True)
class MinerBinaryConfig:
    name: str
    executable: str
    extra_args: tuple[str, ...] = ()


@dataclass(frozen=True)
class SafetyConfig:
    max_gpu_temp_c: float = 78
    max_memory_temp_c: float = 96
    min_hashrate_hs: float = 1
    restart_after_failures: int = 3


@dataclass(frozen=True)
class EconomicsConfig:
    electricity_usd_per_kwh: float = 0.12
    default_coin_price_usd: float = 1.0


@dataclass(frozen=True)
class PlatformConfig:
    pools: list[PoolConfig] = field(default_factory=list)
    wallets: list[WalletConfig] = field(default_factory=list)
    miners: list[MinerBinaryConfig] = field(default_factory=list)
    safety: SafetyConfig = field(default_factory=SafetyConfig)
    economics: EconomicsConfig = field(default_factory=EconomicsConfig)
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    def primary_pool(self) -> PoolConfig:
        if not self.pools:
            raise ValueError("At least one mining pool must be configured.")
        return self.pools[0]

    def wallet_for(self, coin_symbol: str) -> WalletConfig:
        for wallet in self.wallets:
            if wallet.coin_symbol.lower() == coin_symbol.lower():
                return wallet
        raise ValueError(f"No wallet configured for coin '{coin_symbol}'.")

    def miner(self, name: str) -> MinerBinaryConfig:
        for miner in self.miners:
            if miner.name.lower() == name.lower():
                return miner
        raise ValueError(f"No miner binary configured with name '{name}'.")


def load_config(path: str | Path) -> PlatformConfig:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return PlatformConfig(
        pools=[PoolConfig(**item) for item in data.get("pools", [])],
        wallets=[WalletConfig(**item) for item in data.get("wallets", [])],
        miners=[
            MinerBinaryConfig(
                name=item["name"],
                executable=item["executable"],
                extra_args=tuple(item.get("extra_args", ())),
            )
            for item in data.get("miners", [])
        ],
        safety=SafetyConfig(**data.get("safety", {})),
        economics=EconomicsConfig(**data.get("economics", {})),
        ollama_url=data.get("ollama_url", "http://localhost:11434"),
        ollama_model=data.get("ollama_model", "llama3.1"),
    )

