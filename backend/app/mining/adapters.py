from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.config import MinerBinaryConfig, PoolConfig, WalletConfig
from app.mining.miner_process import MinerCommand


@dataclass(frozen=True)
class MinerProfile:
    name: str
    miner_name: str
    algorithm: str
    intensity: int | None = None
    device_filter: tuple[str, ...] = ()


class MinerAdapter:
    miner_name: str

    def build_command(
        self,
        miner: MinerBinaryConfig,
        pool: PoolConfig,
        wallet: WalletConfig,
        profile: MinerProfile,
    ) -> MinerCommand:
        raise NotImplementedError


class LolMinerAdapter(MinerAdapter):
    miner_name = "lolminer"

    def build_command(
        self,
        miner: MinerBinaryConfig,
        pool: PoolConfig,
        wallet: WalletConfig,
        profile: MinerProfile,
    ) -> MinerCommand:
        user = f"{wallet.address}.{wallet.worker_name}"
        args = [
            "--algo",
            pool.algorithm,
            "--pool",
            pool.url,
            "--user",
            user,
            "--watchdog",
            "exit",
            *miner.extra_args,
        ]
        if profile.device_filter:
            args.extend(["--devices", ",".join(profile.device_filter)])
        return MinerCommand(executable=Path(miner.executable), args=tuple(args))


class BzMinerAdapter(MinerAdapter):
    miner_name = "bzminer"

    def build_command(
        self,
        miner: MinerBinaryConfig,
        pool: PoolConfig,
        wallet: WalletConfig,
        profile: MinerProfile,
    ) -> MinerCommand:
        user = f"{wallet.address}.{wallet.worker_name}"
        args = [
            "-a",
            pool.algorithm,
            "-p",
            pool.url,
            "-w",
            user,
            "--nc",
            "1",
            *miner.extra_args,
        ]
        if profile.device_filter:
            args.extend(["--devices", ",".join(profile.device_filter)])
        return MinerCommand(executable=Path(miner.executable), args=tuple(args))


class MinerAdapterRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, MinerAdapter] = {}

    def register(self, adapter: MinerAdapter) -> None:
        self._adapters[adapter.miner_name] = adapter

    def get(self, miner_name: str) -> MinerAdapter:
        try:
            return self._adapters[miner_name.lower()]
        except KeyError as exc:
            known = ", ".join(sorted(self._adapters)) or "none"
            raise ValueError(f"Unsupported miner '{miner_name}'. Known miners: {known}") from exc


def default_miner_adapter_registry() -> MinerAdapterRegistry:
    registry = MinerAdapterRegistry()
    registry.register(LolMinerAdapter())
    registry.register(BzMinerAdapter())
    return registry

