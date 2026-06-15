from __future__ import annotations

import argparse
import platform
import time

from miner_agent.client import BackendClient
from miner_agent.hardware import detect_gpus, hostname
from miner_agent.runtime import AgentRuntime


def main() -> None:
    parser = argparse.ArgumentParser(description="Mining worker agent")
    parser.add_argument("--backend", default="http://localhost:8000")
    parser.add_argument("--config", default=None)
    parser.add_argument("--rig-id", default=hostname())
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    client = BackendClient(args.backend)
    runtime = AgentRuntime.from_config_path(args.config) if args.config else None
    gpus = detect_gpus()
    client.register(args.rig_id, hostname(), platform.system(), gpus)

    while True:
        current_gpus = detect_gpus()
        client.heartbeat(args.rig_id)
        for gpu in current_gpus:
            client.telemetry(
                {
                    "worker_id": f"{args.rig_id}:{gpu.id}",
                    "algorithm": "unknown",
                    "hashrate_hs": 0,
                    "accepted_shares": 0,
                    "rejected_shares": 0,
                    "stale_shares": 0,
                    "power_watts": gpu.power_watts,
                    "temperature_c": gpu.temperature_c,
                }
            )
        if runtime:
            for action in runtime.supervise():
                client.telemetry(
                    {
                        "worker_id": f"{args.rig_id}:agent",
                        "algorithm": "agent",
                        "hashrate_hs": 0,
                        "accepted_shares": 0,
                        "rejected_shares": 0,
                        "stale_shares": 0,
                        "power_watts": None,
                        "temperature_c": None,
                    }
                )
            for action in runtime.enforce_safety(current_gpus):
                client.telemetry(
                    {
                        "worker_id": f"{args.rig_id}:agent",
                        "algorithm": "agent",
                        "hashrate_hs": 0,
                        "accepted_shares": 0,
                        "rejected_shares": 0,
                        "stale_shares": 0,
                        "power_watts": None,
                        "temperature_c": None,
                    }
                )
            for command in client.fetch_commands(args.rig_id):
                result = runtime.execute(command)
                client.acknowledge(
                    args.rig_id,
                    str(command["command_id"]),
                    failed=not result.success,
                    result_message=result.message,
                )
        if args.once:
            return
        time.sleep(15)


if __name__ == "__main__":
    main()
