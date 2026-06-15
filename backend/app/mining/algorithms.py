from __future__ import annotations

import hashlib
import time
from collections.abc import Callable
from dataclasses import dataclass

from .models import MiningJob, NonceResult


HashFunction = Callable[[bytes], bytes]


def sha256d(payload: bytes) -> bytes:
    """Bitcoin-style double SHA-256, useful for engine simulation."""

    return hashlib.sha256(hashlib.sha256(payload).digest()).digest()


@dataclass(frozen=True)
class PowAlgorithm:
    name: str
    hash_function: HashFunction
    nonce_bytes: int = 8

    def hash_with_nonce(self, payload: bytes, nonce: int) -> str:
        nonce_bytes = nonce.to_bytes(self.nonce_bytes, "little", signed=False)
        return self.hash_function(payload + nonce_bytes)[::-1].hex()

    def search_nonce(
        self,
        job: MiningJob,
        worker_id: str,
        start_nonce: int = 0,
        max_nonce: int = 500_000,
    ) -> NonceResult:
        payload = bytes.fromhex(job.payload_hex)
        target = int(job.target_hex, 16)
        started = time.perf_counter()

        for offset in range(max_nonce):
            nonce = start_nonce + offset
            hash_hex = self.hash_with_nonce(payload, nonce)
            if int(hash_hex, 16) <= target:
                return NonceResult(
                    job_id=job.job_id,
                    nonce=nonce,
                    hash_hex=hash_hex,
                    meets_target=True,
                    worker_id=worker_id,
                    checked_hashes=offset + 1,
                    elapsed_seconds=time.perf_counter() - started,
                )

        last_nonce = start_nonce + max_nonce - 1
        return NonceResult(
            job_id=job.job_id,
            nonce=last_nonce,
            hash_hex=self.hash_with_nonce(payload, last_nonce),
            meets_target=False,
            worker_id=worker_id,
            checked_hashes=max_nonce,
            elapsed_seconds=time.perf_counter() - started,
        )


class AlgorithmRegistry:
    def __init__(self) -> None:
        self._algorithms: dict[str, PowAlgorithm] = {}

    def register(self, algorithm: PowAlgorithm) -> None:
        self._algorithms[algorithm.name] = algorithm

    def get(self, name: str) -> PowAlgorithm:
        try:
            return self._algorithms[name]
        except KeyError as exc:
            known = ", ".join(sorted(self._algorithms)) or "none"
            raise ValueError(f"Unsupported algorithm '{name}'. Known algorithms: {known}") from exc


def default_algorithm_registry() -> AlgorithmRegistry:
    registry = AlgorithmRegistry()
    registry.register(PowAlgorithm(name="sha256d-sim", hash_function=sha256d))
    return registry

