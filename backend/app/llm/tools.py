from __future__ import annotations

from app.control.store import ControlStore


class MiningReadOnlyTools:
    def __init__(self, store: ControlStore) -> None:
        self.store = store

    def fleet_status(self) -> dict[str, object]:
        return {
            "rig_count": len(self.store.rigs),
            "workers": [
                {
                    "worker_id": item.worker_id,
                    "algorithm": item.algorithm,
                    "hashrate_hs": item.hashrate_hs,
                    "accepted_shares": item.accepted_shares,
                    "rejected_shares": item.rejected_shares,
                    "temperature_c": item.temperature_c,
                    "power_watts": item.power_watts,
                }
                for item in self.store.telemetry.values()
            ],
            "recent_events": self.store.events[-20:],
        }

