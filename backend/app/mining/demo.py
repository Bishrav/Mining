from __future__ import annotations

import sys
from pathlib import Path
from secrets import token_hex

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.mining.algorithms import default_algorithm_registry
from app.mining.models import MiningJob
from app.mining.pow_engine import ProofOfWorkEngine


def main() -> None:
    engine = ProofOfWorkEngine(default_algorithm_registry())
    job = MiningJob(
        algorithm="sha256d-sim",
        payload_hex=token_hex(32),
        target_hex="0000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
        source="simulator",
        reward_coin=0.00001,
        coin_symbol="SIM",
    )

    share = engine.solve_local_job(job, worker_id="rig-001-gpu-001", max_nonce=1_000_000)
    value = engine.estimate_work_value(
        coin_symbol="SIM",
        gross_coin=job.reward_coin or 0,
        coin_price_usd=100,
        power_watts=220,
        elapsed_hours=1 / 60,
        electricity_usd_per_kwh=0.12,
        pool_fee_percent=1,
    )
    telemetry = engine.worker_telemetry("rig-001-gpu-001")

    print(f"job_id={share.job_id}")
    print(f"status={share.status.value}")
    print(f"nonce={share.nonce}")
    print(f"hash={share.hash_hex}")
    print(f"hashrate_hs={telemetry.hashrate_hs:.2f}" if telemetry else "hashrate_hs=0")
    print(f"gross_usd={value.gross_usd:.6f}")
    print(f"net_usd={value.net_usd:.6f}")


if __name__ == "__main__":
    main()
