from __future__ import annotations

import json
import urllib.request
from dataclasses import asdict

from miner_agent.hardware import LocalGPU


class BackendClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def register(self, rig_id: str, hostname: str, os_name: str, gpus: list[LocalGPU]) -> None:
        self._post(
            "/agent/register",
            {
                "rig_id": rig_id,
                "hostname": hostname,
                "os_name": os_name,
                "gpus": [
                    {
                        "id": gpu.id,
                        "name": gpu.name,
                        "vendor": gpu.vendor,
                        "memory_mb": gpu.memory_mb,
                    }
                    for gpu in gpus
                ],
            },
        )

    def heartbeat(self, rig_id: str) -> None:
        self._post("/agent/heartbeat", {"rig_id": rig_id})

    def telemetry(self, payload: dict[str, object]) -> None:
        self._post("/agent/telemetry", payload)

    def fetch_commands(self, rig_id: str) -> list[dict[str, object]]:
        request = urllib.request.Request(f"{self.base_url}/agent/{rig_id}/commands")
        with urllib.request.urlopen(request, timeout=10) as response:
            return list(json.loads(response.read().decode("utf-8")))

    def acknowledge(
        self,
        rig_id: str,
        command_id: str,
        failed: bool = False,
        result_message: str | None = None,
    ) -> None:
        self._post(
            "/agent/commands/ack",
            {
                "rig_id": rig_id,
                "command_id": command_id,
                "failed": failed,
                "result_message": result_message,
            },
        )

    def _post(self, path: str, payload: dict[str, object]) -> None:
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10):
            return
