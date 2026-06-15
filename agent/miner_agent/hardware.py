from __future__ import annotations

import csv
import json
import socket
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class LocalGPU:
    id: str
    name: str
    vendor: str
    memory_mb: int | None = None
    temperature_c: float | None = None
    power_watts: float | None = None


def hostname() -> str:
    return socket.gethostname()


def detect_nvidia_gpus() -> list[LocalGPU]:
    command = [
        "nvidia-smi",
        "--query-gpu=index,name,memory.total,temperature.gpu,power.draw",
        "--format=csv,noheader,nounits",
    ]
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=10)
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return []

    gpus: list[LocalGPU] = []
    for row in csv.reader(result.stdout.splitlines()):
        if len(row) < 5:
            continue
        index, name, memory, temperature, power = [value.strip() for value in row[:5]]
        gpus.append(
            LocalGPU(
                id=f"nvidia-{index}",
                name=name,
                vendor="nvidia",
                memory_mb=_int_or_none(memory),
                temperature_c=_float_or_none(temperature),
                power_watts=_float_or_none(power),
            )
        )
    return gpus


def detect_gpus() -> list[LocalGPU]:
    nvidia = detect_nvidia_gpus()
    if nvidia:
        return nvidia
    return detect_windows_display_gpus()


def detect_windows_display_gpus() -> list[LocalGPU]:
    command = [
        "powershell",
        "-NoProfile",
        "-Command",
        "Get-CimInstance Win32_VideoController | "
        "Select-Object Name,AdapterRAM,PNPDeviceID | ConvertTo-Json",
    ]
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=10)
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return []

    if not result.stdout.strip():
        return []

    try:
        raw = json.loads(result.stdout)
    except json.JSONDecodeError:
        return []

    rows = raw if isinstance(raw, list) else [raw]
    gpus: list[LocalGPU] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        name = str(row.get("Name") or "Unknown GPU")
        vendor = _vendor_from_name(name)
        adapter_ram = row.get("AdapterRAM")
        memory_mb = int(adapter_ram / (1024 * 1024)) if isinstance(adapter_ram, int) else None
        gpus.append(
            LocalGPU(
                id=f"{vendor}-{index}",
                name=name,
                vendor=vendor,
                memory_mb=memory_mb,
            )
        )
    return gpus


def _int_or_none(value: str) -> int | None:
    try:
        return int(float(value))
    except ValueError:
        return None


def _float_or_none(value: str) -> float | None:
    try:
        return float(value)
    except ValueError:
        return None


def _vendor_from_name(name: str) -> str:
    lowered = name.lower()
    if "nvidia" in lowered or "geforce" in lowered or "rtx" in lowered or "gtx" in lowered:
        return "nvidia"
    if "amd" in lowered or "radeon" in lowered or "rx " in lowered:
        return "amd"
    if "intel" in lowered:
        return "intel"
    return "unknown"
