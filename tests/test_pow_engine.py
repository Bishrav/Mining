from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from app.mining.algorithms import default_algorithm_registry
from app.mining.models import MiningJob, MiningJobStatus, NonceResult, ShareStatus
from app.mining.pow_engine import ProofOfWorkEngine


class ProofOfWorkEngineTests(unittest.TestCase):
    def test_accepts_valid_simulated_share(self) -> None:
        engine = ProofOfWorkEngine(default_algorithm_registry())
        job = MiningJob(
            algorithm="sha256d-sim",
            payload_hex="00" * 32,
            target_hex="00ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
        )

        share = engine.solve_local_job(job, "worker-1", max_nonce=1_000_000)

        self.assertEqual(share.status, ShareStatus.ACCEPTED)
        self.assertIsNotNone(engine.worker_telemetry("worker-1"))

    def test_rejects_wrong_job_result(self) -> None:
        engine = ProofOfWorkEngine(default_algorithm_registry())
        job = MiningJob(algorithm="sha256d-sim", payload_hex="00" * 32, target_hex="ff" * 32)
        result = NonceResult(
            job_id="different-job",
            nonce=1,
            hash_hex="00" * 32,
            meets_target=True,
            worker_id="worker-1",
            checked_hashes=1,
            elapsed_seconds=0.1,
        )

        share = engine.submit_nonce(job, result)

        self.assertEqual(share.status, ShareStatus.ERROR)

    def test_rejects_worker_claim_when_hash_does_not_meet_target(self) -> None:
        engine = ProofOfWorkEngine(default_algorithm_registry())
        job = MiningJob(algorithm="sha256d-sim", payload_hex="00" * 32, target_hex="00" * 32)
        result = NonceResult(
            job_id=job.job_id,
            nonce=1,
            hash_hex="ff" * 32,
            meets_target=True,
            worker_id="worker-1",
            checked_hashes=1,
            elapsed_seconds=0.1,
        )

        share = engine.submit_nonce(job, result)

        self.assertEqual(share.status, ShareStatus.REJECTED)

    def test_marks_expired_job_share_as_stale(self) -> None:
        engine = ProofOfWorkEngine(default_algorithm_registry())
        job = MiningJob(
            algorithm="sha256d-sim",
            payload_hex="00" * 32,
            target_hex="ff" * 32,
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        )
        result = NonceResult(
            job_id=job.job_id,
            nonce=1,
            hash_hex="00" * 32,
            meets_target=True,
            worker_id="worker-1",
            checked_hashes=1,
            elapsed_seconds=0.1,
        )

        share = engine.submit_nonce(job, result)
        summary = engine.job_summary(job.job_id)

        self.assertEqual(share.status, ShareStatus.STALE)
        self.assertEqual(summary.status, MiningJobStatus.EXPIRED)
        self.assertEqual(summary.stale_shares, 1)

    def test_tracks_mining_session_lifecycle(self) -> None:
        engine = ProofOfWorkEngine(default_algorithm_registry())
        session = engine.start_session(
            worker_id="worker-1",
            miner_name="lolminer",
            algorithm="etchash",
            pool_name="pool",
            coin_symbol="ETC",
        )

        ended = engine.end_session(session.session_id)

        self.assertTrue(session.is_active)
        self.assertFalse(ended.is_active)
        self.assertIsNotNone(ended.ended_at)

    def test_estimates_net_value(self) -> None:
        engine = ProofOfWorkEngine(default_algorithm_registry())
        value = engine.estimate_work_value(
            coin_symbol="SIM",
            gross_coin=1,
            coin_price_usd=10,
            power_watts=1000,
            elapsed_hours=2,
            electricity_usd_per_kwh=0.5,
            pool_fee_percent=10,
        )

        self.assertEqual(value.gross_usd, 10)
        self.assertEqual(value.pool_fee_usd, 1)
        self.assertEqual(value.electricity_cost_usd, 1)
        self.assertEqual(value.net_usd, 8)


if __name__ == "__main__":
    unittest.main()
