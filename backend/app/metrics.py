from __future__ import annotations

from app.control.store import ControlStore


def prometheus_metrics(store: ControlStore) -> str:
    lines = [
        "# HELP miner_worker_hashrate_hs Latest worker hashrate in hashes per second.",
        "# TYPE miner_worker_hashrate_hs gauge",
    ]
    for telemetry in store.telemetry.values():
        labels = f'worker_id="{telemetry.worker_id}",algorithm="{telemetry.algorithm}"'
        lines.append(f"miner_worker_hashrate_hs{{{labels}}} {telemetry.hashrate_hs}")
        lines.append(f"miner_worker_accepted_shares{{{labels}}} {telemetry.accepted_shares}")
        lines.append(f"miner_worker_rejected_shares{{{labels}}} {telemetry.rejected_shares}")
        lines.append(f"miner_worker_stale_shares{{{labels}}} {telemetry.stale_shares}")
        if telemetry.power_watts is not None:
            lines.append(f"miner_worker_power_watts{{{labels}}} {telemetry.power_watts}")
        if telemetry.temperature_c is not None:
            lines.append(f"miner_worker_temperature_c{{{labels}}} {telemetry.temperature_c}")
    lines.append(f"miner_registered_rigs {len(store.rigs)}")
    return "\n".join(lines) + "\n"

