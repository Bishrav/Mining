from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from .algorithms import AlgorithmRegistry
from .models import (
    JobSummary,
    MiningJob,
    MiningJobStatus,
    MiningSession,
    NonceResult,
    ShareResult,
    ShareStatus,
    WorkValue,
    WorkerTelemetry,
)


@dataclass
class PowEngineState:
    jobs: dict[str, MiningJob] = field(default_factory=dict)
    job_statuses: dict[str, MiningJobStatus] = field(default_factory=dict)
    sessions: dict[str, MiningSession] = field(default_factory=dict)
    accepted_shares: list[ShareResult] = field(default_factory=list)
    rejected_shares: list[ShareResult] = field(default_factory=list)
    stale_shares: list[ShareResult] = field(default_factory=list)
    error_shares: list[ShareResult] = field(default_factory=list)
    telemetry: dict[str, WorkerTelemetry] = field(default_factory=dict)


class ProofOfWorkEngine:
    """Coordinates proof-of-work jobs and records mining outcomes."""

    def __init__(self, algorithms: AlgorithmRegistry) -> None:
        self.algorithms = algorithms
        self.state = PowEngineState()

    def register_job(self, job: MiningJob) -> MiningJob:
        self.state.jobs[job.job_id] = job
        self.state.job_statuses[job.job_id] = (
            MiningJobStatus.EXPIRED if job.is_expired else MiningJobStatus.ACTIVE
        )
        return job

    def start_session(
        self,
        worker_id: str,
        miner_name: str,
        algorithm: str,
        pool_name: str,
        coin_symbol: str,
    ) -> MiningSession:
        session = MiningSession(
            session_id=str(uuid4()),
            worker_id=worker_id,
            miner_name=miner_name,
            algorithm=algorithm,
            pool_name=pool_name,
            coin_symbol=coin_symbol,
        )
        self.state.sessions[session.session_id] = session
        return session

    def end_session(self, session_id: str) -> MiningSession:
        session = self.state.sessions[session_id]
        ended = MiningSession(
            session_id=session.session_id,
            worker_id=session.worker_id,
            miner_name=session.miner_name,
            algorithm=session.algorithm,
            pool_name=session.pool_name,
            coin_symbol=session.coin_symbol,
            started_at=session.started_at,
            ended_at=datetime.now(timezone.utc),
        )
        self.state.sessions[session_id] = ended
        return ended

    def solve_local_job(
        self,
        job: MiningJob,
        worker_id: str,
        start_nonce: int = 0,
        max_nonce: int = 500_000,
    ) -> ShareResult:
        self.register_job(job)
        algorithm = self.algorithms.get(job.algorithm)
        nonce_result = algorithm.search_nonce(
            job=job,
            worker_id=worker_id,
            start_nonce=start_nonce,
            max_nonce=max_nonce,
        )
        return self.submit_nonce(job, nonce_result)

    def submit_nonce(self, job: MiningJob, nonce_result: NonceResult) -> ShareResult:
        if job.job_id not in self.state.jobs:
            self.register_job(job)

        if nonce_result.job_id != job.job_id:
            share = ShareResult(
                job_id=job.job_id,
                status=ShareStatus.ERROR,
                nonce=nonce_result.nonce,
                hash_hex=nonce_result.hash_hex,
                worker_id=nonce_result.worker_id,
                reason="Nonce result belongs to a different job.",
            )
            self._record_share(share, job.algorithm)
            return share

        if job.is_expired:
            self.state.job_statuses[job.job_id] = MiningJobStatus.EXPIRED
            share = ShareResult(
                job_id=job.job_id,
                status=ShareStatus.STALE,
                nonce=nonce_result.nonce,
                hash_hex=nonce_result.hash_hex,
                worker_id=nonce_result.worker_id,
                reason="Job expired before nonce submission.",
            )
            self._record_share(share, job.algorithm, nonce_result)
            return share

        meets_target = self._hash_meets_target(job, nonce_result.hash_hex)
        status = ShareStatus.ACCEPTED if meets_target else ShareStatus.REJECTED
        share = ShareResult(
            job_id=job.job_id,
            status=status,
            nonce=nonce_result.nonce,
            hash_hex=nonce_result.hash_hex,
            worker_id=nonce_result.worker_id,
            reason=None if status == ShareStatus.ACCEPTED else "Hash did not meet target.",
        )
        self._record_share(share, job.algorithm, nonce_result)
        if status == ShareStatus.ACCEPTED:
            self.state.job_statuses[job.job_id] = MiningJobStatus.COMPLETED
        return share

    def job_summary(self, job_id: str) -> JobSummary:
        shares = [
            *self.state.accepted_shares,
            *self.state.rejected_shares,
            *self.state.stale_shares,
            *self.state.error_shares,
        ]
        return JobSummary(
            job_id=job_id,
            status=self.state.job_statuses[job_id],
            accepted_shares=sum(1 for share in shares if share.job_id == job_id and share.status == ShareStatus.ACCEPTED),
            rejected_shares=sum(1 for share in shares if share.job_id == job_id and share.status == ShareStatus.REJECTED),
            stale_shares=sum(1 for share in shares if share.job_id == job_id and share.status == ShareStatus.STALE),
            error_shares=sum(1 for share in shares if share.job_id == job_id and share.status == ShareStatus.ERROR),
        )

    def estimate_work_value(
        self,
        coin_symbol: str,
        gross_coin: float,
        coin_price_usd: float,
        power_watts: float,
        elapsed_hours: float,
        electricity_usd_per_kwh: float,
        pool_fee_percent: float,
    ) -> WorkValue:
        electricity_cost = (power_watts / 1000) * elapsed_hours * electricity_usd_per_kwh
        return WorkValue(
            coin_symbol=coin_symbol,
            gross_coin=gross_coin,
            coin_price_usd=coin_price_usd,
            electricity_cost_usd=electricity_cost,
            pool_fee_percent=pool_fee_percent,
        )

    def worker_telemetry(self, worker_id: str) -> WorkerTelemetry | None:
        return self.state.telemetry.get(worker_id)

    def _record_share(
        self,
        share: ShareResult,
        algorithm: str,
        nonce_result: NonceResult | None = None,
    ) -> None:
        if share.status == ShareStatus.ACCEPTED:
            self.state.accepted_shares.append(share)
        elif share.status == ShareStatus.REJECTED:
            self.state.rejected_shares.append(share)
        elif share.status == ShareStatus.STALE:
            self.state.stale_shares.append(share)
        else:
            self.state.error_shares.append(share)

        current = self.state.telemetry.get(share.worker_id)
        hashrate = current.hashrate_hs if current else 0
        if nonce_result and nonce_result.elapsed_seconds > 0:
            hashrate = nonce_result.checked_hashes / nonce_result.elapsed_seconds

        self.state.telemetry[share.worker_id] = WorkerTelemetry(
            worker_id=share.worker_id,
            algorithm=algorithm,
            hashrate_hs=hashrate,
            accepted_shares=(current.accepted_shares if current else 0)
            + (1 if share.status == ShareStatus.ACCEPTED else 0),
            rejected_shares=(current.rejected_shares if current else 0)
            + (1 if share.status == ShareStatus.REJECTED else 0),
            stale_shares=(current.stale_shares if current else 0)
            + (1 if share.status == ShareStatus.STALE else 0),
            power_watts=current.power_watts if current else None,
            temperature_c=current.temperature_c if current else None,
        )

    def _hash_meets_target(self, job: MiningJob, hash_hex: str) -> bool:
        try:
            return int(hash_hex, 16) <= int(job.target_hex, 16)
        except ValueError:
            return False
