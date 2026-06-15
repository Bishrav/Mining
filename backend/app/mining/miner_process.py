from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class MinerCommand:
    executable: Path
    args: tuple[str, ...]
    working_directory: Path | None = None


class MinerProcess:
    """Thin process wrapper for real miners such as lolMiner, XMRig, or SRBMiner."""

    def __init__(self, command: MinerCommand) -> None:
        self.command = command
        self._process: subprocess.Popen[str] | None = None

    @property
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def start(self) -> None:
        if self.is_running:
            return

        self._process = subprocess.Popen(
            [str(self.command.executable), *self.command.args],
            cwd=str(self.command.working_directory) if self.command.working_directory else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

    def stop(self, timeout_seconds: float = 10) -> None:
        if not self._process:
            return

        self._process.terminate()
        try:
            self._process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait(timeout=5)

    def read_line(self) -> str | None:
        if not self._process or not self._process.stdout:
            return None
        return self._process.stdout.readline()

